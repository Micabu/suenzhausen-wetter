import sqlite3, pandas as pd, json, os, sys
from datetime import timedelta

DB_PATH = sys.argv[1] if len(sys.argv) > 1 else "/config/.storage/unwetter_ki_daten.db"
CSV_PATH = sys.argv[2] if len(sys.argv) > 2 else "/config/suenzhausen_ki/daten.csv"
# FIX K5: Ereignisse liegen jetzt in /config/unwetter_ki_daten (Fallback: alter Ort im Komponentenordner)
EVENTS_DATEIEN = ["/config/unwetter_ki_daten/gelernte_ereignisse.json", "/config/custom_components/unwetter_ki/gelernte_ereignisse.json"]

def lade_ereignisse():
    for pfad in EVENTS_DATEIEN:
        if os.path.exists(pfad):
            try: return json.load(open(pfad, "r", encoding="utf-8"))
            except Exception: pass
    return []

con = sqlite3.connect(DB_PATH)
df = pd.read_sql("SELECT * FROM weather_data", con)
con.close()
df['time'] = pd.to_datetime(df['time'])
df['wind_gusts'] = df.get('wind_gusts', pd.Series(0.0, index=df.index)).fillna(0.0)
df['pressure_msl'] = df.get('pressure_msl', pd.Series(1013.2, index=df.index)).fillna(1013.2)

df_max = df.groupby('time').agg({'icon_rain': 'max', 'ecmwf_rain': 'max', 'gfs_rain': 'max', 'soil_moisture_0': 'max', 'wind_gusts': 'max', 'pressure_msl': 'min'}).reset_index().sort_values('time')
df_max['forecast_max'] = df_max[['icon_rain', 'ecmwf_rain', 'gfs_rain']].max(axis=1)
df_max['rain_1h'] = df_max['forecast_max']
df_max['rain_3h'] = df_max['forecast_max'].rolling(3).sum().fillna(0)
df_max['rain_24h'] = df_max['forecast_max'].rolling(24).sum().fillna(0)
df_max['runoff_index'] = df_max['rain_3h'] * df_max['soil_moisture_0']
df_max['wind_gusts_max'] = df_max['wind_gusts']
df_max['pressure_drop_3h'] = (df_max['pressure_msl'].shift(3) - df_max['pressure_msl']).clip(lower=0).fillna(0)

df_max['label'] = 0
for s, e in lade_ereignisse():
    df_max.loc[(df_max['time'] >= pd.to_datetime(s) - timedelta(hours=6)) & (df_max['time'] <= pd.to_datetime(e)), 'label'] = 1

feats = ['rain_1h', 'rain_3h', 'rain_24h', 'soil_moisture_0', 'runoff_index', 'wind_gusts_max', 'pressure_drop_3h']
df_daily = df_max.groupby(df_max['time'].dt.strftime('%Y-%m-%d')).agg({**{k: 'max' for k in feats}, 'label': 'max'}).reset_index()
df_daily.rename(columns={"time": "datum"}).to_csv(CSV_PATH, index=False)
print(f"Erfolg! {len(df_daily)} Tage mit {len(feats)} Booster-Features exportiert.")

mos = {"bias": {}, "treffer_quote": {}, "modell_gewichte": {"icon_d2": 70, "ecmwf_ifs025": 20, "gfs_seamless": 10}}
n_valid = df[df["precipitation"].notna() & (df["icon_rain"].notna())]
for m_col, m_key in [("icon_rain", "icon_d2"), ("ecmwf_rain", "ecmwf_ifs025"), ("gfs_rain", "gfs_seamless")]:
    sub = n_valid[n_valid[m_col].notna()]
    if len(sub) >= 24:
        obs, pred = sub["precipitation"].clip(lower=0), sub[m_col].clip(lower=0)
        ratio = float((obs.sum() + 5.0) / (pred.sum() + 5.0))
        mos["bias"][m_key] = round(min(1.5, max(0.6, ratio)), 3)
        hits = ((obs >= 0.5) == (pred >= 0.5)).mean() * 100.0
        mos["treffer_quote"][m_key] = round(float(hits), 1)
    else:
        mos["bias"][m_key], mos["treffer_quote"][m_key] = 1.0, 82.0
tot_q = sum(mos["treffer_quote"].values()) or 1.0
for k in mos["modell_gewichte"]:
    mos["modell_gewichte"][k] = round((mos["treffer_quote"][k] / tot_q) * 100)
with open(("/config/.storage/unwetter_ki_mos.json" if os.path.exists("/config/.storage") else "/homeassistant/.storage/unwetter_ki_mos.json"), "w", encoding="utf-8") as f:
    json.dump(mos, f, ensure_ascii=False, indent=2)
print("KI-MOS gespeichert:", mos)
