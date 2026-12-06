import requests
import pandas as pd
import json
import os
from datetime import datetime
import ki_modell  # Nutzt dein exportiertes KI-Modell ohne scikit-learn!

ORDNER = os.path.dirname(os.path.abspath(__file__))
STATUS_DATEI = os.path.join(ORDNER, "status.json")
NTFY_TOPIC = "suenzhausen_sturzflut_alarm_fs"

PUNKTE = {
    "Suenzhausen": (48.4235, 11.6885),
    "Viehhausen": (48.4150, 11.6550),
    "Gremertshausen": (48.4040, 11.6850)
}

ergebnisse_orte = {}
max_flut_risiko = 0.0
max_regen_3h = 0.0
max_bodenfeuchte = 0.0
max_boeen_kmh = 0.0
max_cape = 0.0
hagel_code_erkannt = False
gewitter_aktiv = False

print("Starte Multi-Daten-Sammlung für den Trichter Sünzhausen...")

for ort, (lat, lon) in PUNKTE.items():
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "past_days": 7,
        "forecast_days": 1,
        "models": "icon_d2",
        "hourly": "precipitation,soil_moisture_0_to_7cm,soil_moisture_7_to_28cm,wind_gusts_10m,cape,weather_code",
        "timezone": "Europe/Berlin"
    }
    res = requests.get(url, params=params, timeout=20).json()
    
    df = pd.DataFrame({
        "Zeitpunkt": pd.to_datetime(res["hourly"]["time"]),
        "Niederschlag_mm": res["hourly"]["precipitation"],
        "Bodenfeuchte_oben_m3": res["hourly"]["soil_moisture_0_to_7cm"],
        "Bodenfeuchte_tiefer_m3": res["hourly"]["soil_moisture_7_to_28cm"],
        "Boeen_kmh": res["hourly"]["wind_gusts_10m"],
        "CAPE": res["hourly"]["cape"],
        "Wettercode": res["hourly"]["weather_code"]
    }).fillna(0)

    df["Regen_3h_Summe"] = df["Niederschlag_mm"].rolling(window=3).sum().fillna(0)
    df["Regen_7Tage_Summe"] = df["Niederschlag_mm"].rolling(window=24*7).sum().fillna(0)

    jetzt = pd.Timestamp.now().floor("h")
    fenster = df[(df["Zeitpunkt"] >= jetzt) & (df["Zeitpunkt"] <= jetzt + pd.Timedelta(hours=3))].copy()

    features = ["Niederschlag_mm", "Regen_3h_Summe", "Regen_7Tage_Summe", "Bodenfeuchte_oben_m3", "Bodenfeuchte_tiefer_m3"]
    
    # KI-Wahrscheinlichkeit für jede Stunde im Fenster berechnen
    wahrscheinlichkeiten = []
    for _, zeile in fenster[features].iterrows():
        score = ki_modell.score(zeile.tolist())
        # score[1] ist die Wahrscheinlichkeit für Klasse 1 (Hochwasser)
        prob = score[1] if isinstance(score, list) else float(score)
        wahrscheinlichkeiten.append(prob)

    risiko_ort = float(max(wahrscheinlichkeiten)) * 100

    regen_3h_ort = float(fenster["Regen_3h_Summe"].max())
    boden_ort = float(fenster["Bodenfeuchte_oben_m3"].iloc[0])
    boeen_ort = float(fenster["Boeen_kmh"].max())
    cape_ort = float(fenster["CAPE"].max())
    codes = fenster["Wettercode"].tolist()

    ergebnisse_orte[ort] = {
        "flut_risiko_prozent": round(risiko_ort, 1),
        "regen_3h_mm": round(regen_3h_ort, 1),
        "bodenfeuchte": round(boden_ort, 3),
        "boeen_kmh": round(boeen_ort, 1)
    }

    max_flut_risiko = max(max_flut_risiko, risiko_ort)
    max_regen_3h = max(max_regen_3h, regen_3h_ort)
    max_bodenfeuchte = max(max_bodenfeuchte, boden_ort)
    max_boeen_kmh = max(max_boeen_kmh, boeen_ort)
    max_cape = max(max_cape, cape_ort)
    if any(c in [96, 99] for c in codes):
        hagel_code_erkannt = True
    if any(c >= 95 for c in codes):
        gewitter_aktiv = True

dwd_warnungen = []
try:
    dwd_res = requests.get("https://api.brightsky.dev/alerts?lat=48.4235&lon=11.6885", timeout=15).json()
    for alert in dwd_res.get("alerts", []):
        dwd_warnungen.append({
            "event": alert.get("event_de", "Wetterwarnung"),
            "severity": alert.get("severity", "Minor"),
            "headline": alert.get("headline_de", "")
        })
except Exception as e:
    print("DWD-Abruf übersprungen:", e)

hagel_prozent = 0
if hagel_code_erkannt:
    hagel_prozent = 85
elif max_cape >= 1500:
    hagel_prozent = 65
elif max_cape >= 800:
    hagel_prozent = 35
elif max_cape >= 300:
    hagel_prozent = 15

sturm_prozent = min(100, round((max_boeen_kmh / 95.0) * 100))
blitz_prozent = 80 if gewitter_aktiv else min(75, round((max_cape / 1500.0) * 100))

if max_flut_risiko >= 60 or hagel_prozent >= 70 or max_boeen_kmh >= 85:
    ampel = "ROT"
    titel = "AKUTE UNWETTER- / FLUTGEFAHR"
elif max_flut_risiko >= 25 or hagel_prozent >= 35 or max_boeen_kmh >= 60 or len(dwd_warnungen) > 0:
    ampel = "GELB"
    titel = "ERHÖHTE AUFMERKSAMKEIT"
else:
    ampel = "GRUEN"
    titel = "LAGE RUHIG"

status_daten = {
    "aktualisiert": datetime.now().strftime("%d.%m.%Y %H:%M Uhr"),
    "ampel": ampel,
    "titel": titel,
    "gefahren_index": {
        "sturzflut_prozent": round(max_flut_risiko, 1),
        "sturm_prozent": sturm_prozent,
        "hagel_prozent": hagel_prozent,
        "blitz_gewitter_prozent": blitz_prozent
    },
    "spitzenwerte_trichter": {
        "regen_3h_mm": round(max_regen_3h, 1),
        "bodenfeuchte_m3": round(max_bodenfeuchte, 3),
        "max_boeen_kmh": round(max_boeen_kmh, 1),
        "gewitter_energie_cape": round(max_cape, 0)
    },
    "trichter_vergleich": ergebnisse_orte,
    "dwd_warnungen_freising": dwd_warnungen
}

with open(STATUS_DATEI, "w", encoding="utf-8") as f:
    json.dump(status_daten, f, ensure_ascii=False, indent=2)

print(f"[{status_daten['aktualisiert']}] Gesamt: {ampel} | Flut: {max_flut_risiko:.0f}% | Sturm: {sturm_prozent}% | Hagel: {hagel_prozent}% | Blitz: {blitz_prozent}%")

if ampel == "ROT":
    alarm_msg = f"Flut: {max_flut_risiko:.0f}% | Böen: {max_boeen_kmh:.0f} km/h | Hagel: {hagel_prozent}%"
    requests.post(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=alarm_msg.encode("utf-8"),
        headers={"Title": "UNWETTER-ALARM SUENZHAUSEN!", "Priority": "urgent", "Tags": "warning,zap"}
    )
