import sqlite3, pandas as pd, json, os
from datetime import timedelta

DB_PATH = "/config/.storage/unwetter_ki_daten.db"
EVENTS_DATEI = "/config/custom_components/unwetter_ki/gelernte_ereignisse.json"
CSV_PATH = "/homeassistant/suenzhausen_ki/daten.csv"

STANDARD_EREIGNISSE = []
def lade_ereignisse():
    if os.path.exists(EVENTS_DATEI):
        try:
            return json.load(open(EVENTS_DATEI, "r", encoding="utf-8"))
        except Exception:
            pass
    return list(STANDARD_EREIGNISSE)

print("Lade Daten aus der SQLite-Datenbank...")
con = sqlite3.connect(DB_PATH)
df = pd.read_sql("SELECT * FROM weather_data", con)
con.close()

df['time'] = pd.to_datetime(df['time'])

# WICHTIG: Wir nehmen das Maximum der Modelle (nicht ERA5!), da diese im Live-Betrieb genutzt werden.
# Auch die Bodenfeuchte nehmen wir als Maximum des Tages.
df_max = df.groupby('time').agg({
    'icon_rain': 'max',
    'ecmwf_rain': 'max',
    'gfs_rain': 'max',
    'soil_moisture_0': 'max',
    'soil_moisture_7': 'max'
}).reset_index()

# Features auf Basis der Modelle berechnen
df_max['forecast_max'] = df_max[['icon_rain', 'ecmwf_rain', 'gfs_rain']].max(axis=1)
df_max['rain_1h'] = df_max['forecast_max']
df_max['rain_3h'] = df_max['forecast_max'].rolling(3).sum().fillna(0)
df_max['rain_6h'] = df_max['forecast_max'].rolling(6).sum().fillna(0)
df_max['runoff_index'] = df_max['rain_3h'] * df_max['soil_moisture_0']

# Labels setzen
df_max['label'] = 0
events = lade_ereignisse()
for start_str, end_str in events:
    start_dt = pd.to_datetime(start_str)
    end_dt = pd.to_datetime(end_str)
    mask = (df_max['time'] >= (start_dt - timedelta(hours=6))) & (df_max['time'] <= end_dt)
    df_max.loc[mask, 'label'] = 1

# Für das tägliche Modell gruppieren (Maximum pro Tag)
df_max['datum'] = df_max['time'].dt.strftime('%Y-%m-%d')
df_daily = df_max.groupby('datum').agg({
    'rain_1h': 'max',
    'rain_3h': 'max',
    'rain_6h': 'max',
    'soil_moisture_0': 'max',
    'soil_moisture_7': 'max',
    'runoff_index': 'max',
    'label': 'max'
}).reset_index()

# Als CSV speichern
df_daily.to_csv(CSV_PATH, index=False)
print(f"Erfolg! {len(df_daily)} Tage wurden nach {CSV_PATH} exportiert.")
