import subprocess, json, os
from datetime import datetime

BASE = "/config/suenzhausen_ki"
VENV = f"{BASE}/venv/bin/python"
# FIX K5: Trainiertes Modell liegt in /config/unwetter_ki_daten (außerhalb Git-Klon & custom_components),
# die Komponente liest es direkt von dort. Kein "git reset --hard"/HACS-Update überschreibt es mehr.
DATEN_DIR = "/config/unwetter_ki_daten"
MODEL_PATH = f"{DATEN_DIR}/model.json"
LOG_DATEI = "/config/.storage/unwetter_ki_lern_log.json"
SETTINGS_PATH = "/config/.storage/unwetter_ki_settings.json"
JUSTAGE_PATH = "/config/.storage/unwetter_ki_ki_justage.json"

def run_step(cmd):
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise Exception(f"Fehler: {res.stderr.strip().split(chr(10))[-1][:150]}")
    return res

def calc_ki_justage(model, s):
    empf = (s.get("empfindlichkeit", 50.0) - 50.0) / 50.0
    coefs = dict(zip(model.get("features", []), model.get("coef", [])))
    c_soil = max(0.0, coefs.get("soil_moisture_0", 0.0) + 0.3 * coefs.get("soil_moisture_7", 0.0))
    c_r3 = max(0.0, coefs.get("rain_3h", 0.0))
    c_r1 = max(0.0, coefs.get("rain_1h", 0.0))
    c_wind = max(0.0, coefs.get("wind_gusts_max", 0.0) + 0.5 * coefs.get("pressure_drop_3h", 0.0))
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
    run_step([VENV, f"{BASE}/train.py", f"{BASE}/daten.csv", MODEL_PATH])
    table_output = run_step([VENV, f"{BASE}/evaluate.py", f"{BASE}/daten.csv"]).stdout
    new_model = json.load(open(MODEL_PATH)) if os.path.exists(MODEL_PATH) else {}
    settings = json.load(open(SETTINGS_PATH)) if os.path.exists(SETTINGS_PATH) else {}
    ki_vals = calc_ki_justage(new_model, settings)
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
