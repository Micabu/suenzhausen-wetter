import requests
import pandas as pd
import json
import os
from datetime import datetime
import ki_modell

ORDNER = os.path.dirname(os.path.abspath(__file__))
STATUS_DATEI = os.path.join(ORDNER, "status.json")
NTFY_TOPIC = "suenzhausen_sturzflut_alarm_fs"

URL_METEO = "https://api." + "https://open-meteo.com"
URL_DWD = "https://api." + "brightsky.dev/alerts?lat=48.4235&lon=11.6885"
URL_NTFY = "https://" + "ntfy.sh/"

PUNKTE = {
    "Suenzhausen": (48.4235, 11.6885),
    "Viehhausen": (48.4150, 11.6550),
    "Gremertshausen": (48.4040, 11.6850)
}

ergebnisse_orte = {}
max_regen_risiko = 0.0
max_regen_3h = 0.0
max_saettigung_prozent = 0
max_regen_dauer_std = 0
max_boeen_kmh = 0.0
max_cape = 0.0
hagel_code_erkannt = False
gewitter_aktiv = False

print("Starte Multi-Daten-Sammlung für den Trichter Sünzhausen...")

for ort, (lat, lon) in PUNKTE.items():
    params = {
        "latitude": lat,
        "longitude": lon,
        "past_days": 7,
        "forecast_days": 1,
        "hourly": "precipitation,soil_moisture_0_to_7cm,soil_moisture_7_to_28cm,wind_gusts_10m,cape,weather_code",
        "timezone": "Europe/Berlin"
    }
    res = requests.get(URL_METEO, params=params, timeout=20).json()
    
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
    
    # 1. Prüfen: Wie viele Stunden regnet es schon am Stück (bis jetzt)?
    vergangenheit = df[df["Zeitpunkt"] <= jetzt].iloc[::-1]
    dauer_am_stueck = 0
    for regen_wert in vergangenheit["Niederschlag_mm"]:
        if regen_wert >= 0.2:
            dauer_am_stueck += 1
        else:
            break

    # 2. Vorschaufenster (Jetzt + nächste 3 Stunden)
    fenster = df[(df["Zeitpunkt"] >= jetzt) & (df["Zeitpunkt"] <= jetzt + pd.Timedelta(hours=3))].copy()
    features = ["Niederschlag_mm", "Regen_3h_Summe", "Regen_7Tage_Summe", "Bodenfeuchte_oben_m3", "Bodenfeuchte_tiefer_m3"]
    
    wahrscheinlichkeiten = []
    for _, zeile in fenster[features].iterrows():
        score = ki_modell.score(zeile.tolist())
        prob = score[1] if isinstance(score, list) else float(score)
        wahrscheinlichkeiten.append(prob)

    risiko_ort = float(max(wahrscheinlichkeiten)) * 100
    regen_3h_ort = float(fenster["Regen_3h_Summe"].max())
    boden_m3_ort = float(fenster["Bodenfeuchte_oben_m3"].iloc[0])
    
    # Bodensättigung in Prozent berechnen (0.42 m3/m3 = 100 % gesättigter Ackerboden)
    saettigung_ort = min(100, max(0, round((boden_m3_ort / 0.42) * 100)))
    
    boeen_ort = float(fenster["Boeen_kmh"].max())
    cape_ort = float(fenster["CAPE"].max())
    codes = fenster["Wettercode"].tolist()

    ergebnisse_orte[ort] = {
        "regen_risiko_prozent": round(risiko_ort, 1),
        "regen_3h_mm": round(regen_3h_ort, 1),
        "regen_dauer_std": dauer_am_stueck,
        "bodensaettigung_prozent": saettigung_ort,
        "boeen_kmh": round(boeen_ort, 1)
    }

    max_regen_risiko = max(max_regen_risiko, risiko_ort)
    max_regen_3h = max(max_regen_3h, regen_3h_ort)
    max_saettigung_prozent = max(max_saettigung_prozent, saettigung_ort)
    max_regen_dauer_std = max(max_regen_dauer_std, dauer_am_stueck)
    max_boeen_kmh = max(max_boeen_kmh, boeen_ort)
    max_cape = max(max_cape, cape_ort)
    if any(c in [96, 99] for c in codes):
        hagel_code_erkannt = True
    if any(c >= 95 for c in codes):
        gewitter_aktiv = True

# Offizielle DWD-Warnungen (doppelte Einträge herausfiltern)
dwd_warnungen = []
gesehene_texte = set()
try:
    dwd_res = requests.get(URL_DWD, timeout=15).json()
    for alert in dwd_res.get("alerts", []):
        text = alert.get("headline_de") or alert.get("event_de", "Wetterwarnung")
        if text not in gesehene_texte:
            gesehene_texte.add(text)
            dwd_warnungen.append({
                "event": alert.get("event_de", "Wetterwarnung"),
                "severity": alert.get("severity", "Minor"),
                "headline": text
            })
except Exception as e:
    print("DWD-Abruf übersprungen:", e)

# Spezial-Check: Hohe Bodensättigung + einsetzender Starkregen!
kritische_saettigung_starkregen = (max_saettigung_prozent >= 80 and max_regen_3h >= 10.0) or max_regen_risiko >= 60
spezial_warnung = ""
if kritische_saettigung_starkregen:
    spezial_warnung = f"ACHTUNG OBERFLÄCHENABFLUSS: Böden sind zu {max_saettigung_prozent}% gesättigt und es fällt starker Regen ({max_regen_3h:.1f} mm/3h)! Wasser kann auf den Feldern nicht mehr versickern."
elif max_saettigung_prozent >= 85 and max_regen_dauer_std >= 3:
    spezial_warnung = f"BODEN GESAETTIGT ({max_saettigung_prozent}%): Es regnet bereits seit {max_regen_dauer_std} Stunden am Stück. Bei weiterem Regen droht Wasserabfluss aus dem Trichter."

# Hagel, Sturm, Blitz berechnen
hagel_prozent = 85 if hagel_code_erkannt else (65 if max_cape >= 1500 else (35 if max_cape >= 800 else (15 if max_cape >= 300 else 0)))
sturm_prozent = min(100, round((max_boeen_kmh / 95.0) * 100))
blitz_prozent = 80 if gewitter_aktiv else min(75, round((max_cape / 1500.0) * 100))

# Gesamt-Ampel
if kritische_saettigung_starkregen or hagel_prozent >= 70 or max_boeen_kmh >= 85:
    ampel = "ROT"
    titel = "AKUTE UNWETTER- / REGENGEFAHR"
elif max_regen_risiko >= 25 or max_regen_3h >= 8.0 or hagel_prozent >= 35 or max_boeen_kmh >= 60 or len(dwd_warnungen) > 0:
    ampel = "GELB"
    titel = "ERHÖHTE AUFMERKSAMKEIT"
else:
    ampel = "GRUEN"
    titel = "LAGE RUHIG"

status_daten = {
    "aktualisiert": datetime.now().strftime("%d.%m.%Y %H:%M Uhr"),
    "ampel": ampel,
    "titel": titel,
    "spezial_warnung": spezial_warnung,
    "gefahren_index": {
        "regen_prozent": round(max_regen_risiko, 1),
        "sturm_prozent": sturm_prozent,
        "hagel_prozent": hagel_prozent,
        "blitz_gewitter_prozent": blitz_prozent
    },
    "spitzenwerte_trichter": {
        "regen_3h_mm": round(max_regen_3h, 1),
        "regen_dauer_std": max_regen_dauer_std,
        "bodensaettigung_prozent": max_saettigung_prozent,
        "max_boeen_kmh": round(max_boeen_kmh, 1)
    },
    "trichter_vergleich": ergebnisse_orte,
    "dwd_warnungen_freising": dwd_warnungen
}

with open(STATUS_DATEI, "w", encoding="utf-8") as f:
    json.dump(status_daten, f, ensure_ascii=False, indent=2)

print(f"[{status_daten['aktualisiert']}] Gesamt: {ampel} | Regen-Risiko: {max_regen_risiko:.0f}% | Dauer: {max_regen_dauer_std}h | Boden: {max_saettigung_prozent}%")

if ampel == "ROT":
    alarm_msg = spezial_warnung if spezial_warnung else f"Regen-Risiko: {max_regen_risiko:.0f}% | Boden: {max_saettigung_prozent}% | Böen: {max_boeen_kmh:.0f} km/h"
    requests.post(
        URL_NTFY + NTFY_TOPIC,
        data=alarm_msg.encode("utf-8"),
        headers={"Title": "UNWETTER-ALARM SUENZHAUSEN!", "Priority": "urgent", "Tags": "warning,droplet"}
    )
