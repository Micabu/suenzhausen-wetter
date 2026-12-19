import subprocess, json, os, re, shutil
from datetime import datetime

BASE = "/config/suenzhausen_ki"
VENV = f"{BASE}/venv/bin/python"
# FIX K5: Trainiertes Modell liegt in /config/unwetter_ki_daten (außerhalb Git-Klon & custom_components),
# die Komponente liest es direkt von dort. Kein "git reset --hard"/HACS-Update überschreibt es mehr.
DATEN_DIR = "/config/unwetter_ki_daten"
MODEL_PATH = f"{DATEN_DIR}/model.json"
# v2.9.0: alle drei Modelle lernen jede Nacht (Flut Pflicht, Sturm/Hagel optional)
MODELLE = [("Flut", "daten.csv", "model.json"), ("Sturm", "daten_sturm.csv", "model_sturm.json"), ("Hagel", "daten_hagel.csv", "model_hagel.json")]
MIN_AUC, MIN_POS = 0.60, 5  # schlechter/zu wenig Beispiele -> altes Modell bleibt
LOG_DATEI = "/config/.storage/unwetter_ki_lern_log.json"
SETTINGS_PATH = "/config/.storage/unwetter_ki_settings.json"
JUSTAGE_PATH = "/config/.storage/unwetter_ki_ki_justage.json"

def run_step(cmd):
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise Exception(f"Fehler: {res.stderr.strip().split(chr(10))[-1][:150]}")
    return res

def trainiere(name, csv, modell):
    """Trainiert in eine Probedatei; übernimmt sie nur, wenn die Güte reicht. Rückgabe: (Textblock, übernommen)."""
    ziel, probe = f"{DATEN_DIR}/{modell}", f"{DATEN_DIR}/{modell}.neu"
    run_step([VENV, f"{BASE}/train.py", f"{BASE}/{csv}", probe])
    out = run_step([VENV, f"{BASE}/evaluate.py", f"{BASE}/{csv}", "7", name]).stdout
    m = re.search(r"AUC (\d\.\d+) \((\d+) kritische", out)
    auc, pos = (float(m.group(1)), int(m.group(2))) if m else (0.0, 0)
    if auc >= MIN_AUC and pos >= MIN_POS:
        shutil.move(probe, ziel)
        return out, True
    os.remove(probe)
    return f"{name}: behalten (neu AUC {auc:.2f}, {pos} Beispiele, zu unsicher)\n", False

def calc_ki_justage(model, s, sturm=None):
    empf = (s.get("empfindlichkeit", 50.0) - 50.0) / 50.0
    coefs = dict(zip(model.get("features", []), model.get("coef", [])))
    c_soil = max(0.0, coefs.get("soil_moisture_0", 0.0) + 0.3 * coefs.get("soil_moisture_7", 0.0))
    c_r3 = max(0.0, coefs.get("rain_3h", 0.0))
    c_r1 = max(0.0, coefs.get("rain_1h", 0.0))
    # v2.9.0: Sturm-Schwellen richten sich nach dem STURM-Modell (vorher fälschlich Flut-Modell)
    sc = dict(zip((sturm or {}).get("features", []), (sturm or {}).get("coef", [])))
    c_wind = max(0.0, sc.get("wind_gusts_max", 0.0) + 0.5 * sc.get("pressure_drop_3h", 0.0))
    manuell = s.get("auto_ki") == "Manuell (Feste Werte)"
    def adj(std, lock_key, delta, lo, hi, dec=1):
        if manuell or s.get(lock_key, False): return round(std, dec)
        return round(min(hi, max(lo, std + delta)), dec)
    return {
        "boden_schwelle_ki": adj(s.get("boden_schwelle", 80.0), "lock_boden_schwelle", -(c_soil * 0.8 + empf * 3.0), 55.0, 95.0),
        "boden_trocken_ki": adj(s.get("boden_trocken", 22.0), "lock_boden_trocken", (c_soil * 0.3 + empf * 2.0), 12.0, 32.0),
        "regen_hinweis_ki": adj(s.get("regen_hinweis", 10.0), "lock_regen_hinweis", -(c_r3 * 0.35 + empf * 1.5), 4.0, 20.0),
        "regen_1h_alarm_ki": adj(s.get("regen_1h_alarm", 20.0), "lock_regen_1h", -(c_r1 * 0.8 + empf * 2.5), 10.0, 40.0),
        "regen_alarm_ki": adj(s.get("regen_alarm", 28.0), "lock_regen_3h", -(c_r3 * 0.85 + empf * 3.5), 14.0, 50.0),
        "sturm_hinweis_ki": adj(s.get("sturm_hinweis", 60.0), "lock_sturm_hinweis", -(c_wind * 1.5 + empf * 5.0), 45.0, 75.0),
        "sturm_alarm_ki": adj(s.get("sturm_alarm", 85.0), "lock_sturm_alarm", -(c_wind * 2.0 + empf * 7.0), 65.0, 115.0),
    }

try:
    os.makedirs(DATEN_DIR, exist_ok=True)
    old_model = json.load(open(MODEL_PATH)) if os.path.exists(MODEL_PATH) else None
    run_step([VENV, f"{BASE}/export_data.py"])
    teile = []
    for name, csv, modell in MODELLE:
        try:
            teile.append(trainiere(name, csv, modell)[0])
        except Exception as e:
            if name == "Flut": raise
            teile.append(f"{name}: nicht trainiert ({e})\n")
    table_output = "\n".join(teile)
    new_model = json.load(open(MODEL_PATH)) if os.path.exists(MODEL_PATH) else {}
    settings = json.load(open(SETTINGS_PATH)) if os.path.exists(SETTINGS_PATH) else {}
    sturm_pfad = f"{DATEN_DIR}/model_sturm.json"
    sturm_model = json.load(open(sturm_pfad)) if os.path.exists(sturm_pfad) else {}
    ki_vals = calc_ki_justage(new_model, settings, sturm_model)
    with open(JUSTAGE_PATH, "w") as jf: json.dump(ki_vals, jf, indent=4)
    xai_info = f"\n\n🎛️ KI-Schwellenwerte aktualisiert: Boden {ki_vals['boden_schwelle_ki']}%, Dauerregen {ki_vals['regen_alarm_ki']}mm, Sturm {ki_vals['sturm_hinweis_ki']}/{ki_vals['sturm_alarm_ki']}km/h."
    if old_model and len(old_model.get("coef", [])) == len(new_model.get("coef", [])):
        diffs = [abs(n - o) for n, o in zip(new_model["coef"], old_model["coef"])]
        idx = diffs.index(max(diffs))
        xai_info = f"\n\n🧠 Stärkste Gewichts-Änderung: '{new_model['features'][idx]}' ({old_model['coef'][idx]:.2f} -> {new_model['coef'][idx]:.2f})." + xai_info
    with open(LOG_DATEI, "w", encoding="utf-8") as lf:
        json.dump({"info": f"Erfolgreich trainiert am {datetime.now().strftime('%d.%m.%Y um %H:%M')} Uhr.", "raw_output": table_output + xai_info, "timestamp": datetime.now().isoformat()}, lf)
except Exception as e:
    with open(LOG_DATEI, "w", encoding="utf-8") as lf:
        json.dump({"info": str(e), "raw_output": "", "timestamp": datetime.now().isoformat()}, lf)
