import sqlite3, pandas as pd, json, os, sys
from datetime import timedelta

DB_PATH = sys.argv[1] if len(sys.argv) > 1 else "/config/.storage/unwetter_ki_daten.db"
CSV_PATH = sys.argv[2] if len(sys.argv) > 2 else "/config/suenzhausen_ki/daten.csv"
EVENTS_DATEI = "/config/custom_components/unwetter_ki/gelernte_ereignisse.json"

def lade_ereignisse():
    if os.path.exists(EVENTS_DATEI):
        try: return json.load(open(EVENTS_DATEI, "r", encoding="utf-8"))
        except Exception: pass
    return []

con = sqlite3.connect(DB_PATH)
df = pd.read_sql("SELECT * FROM weather_data", con)
con.close()

df['time'] = pd.to_datetime(df['time'])
df['wind_gusts'] = df.get('wind_gusts', pd.Series(0.0, index=df.index)).fillna(0.0)
df['pressure_msl'] = df.get('pressure_msl', pd.Series(1013.2, index=df.index)).fillna(1013.2)

df_max = df.groupby('time').agg({
    'icon_rain': 'max', 'ecmwf_rain': 'max', 'gfs_rain': 'max',
    'soil_moisture_0': 'max', 'soil_moisture_7': 'max',
    'wind_gusts': 'max', 'pressure_msl': 'min'
}).reset_index().sort_values('time')

df_max['forecast_max'] = df_max[['icon_rain', 'ecmwf_rain', 'gfs_rain']].max(axis=1)
df_max['rain_1h'] = df_max['forecast_max']
df_max['rain_3h'] = df_max['forecast_max'].rolling(3).sum().fillna(0)
df_max['rain_6h'] = df_max['forecast_max'].rolling(6).sum().fillna(0)
df_max['runoff_index'] = df_max['rain_3h'] * df_max['soil_moisture_0']
df_max['wind_gusts_max'] = df_max['wind_gusts']
df_max['pressure_drop_3h'] = (df_max['pressure_msl'].shift(3) - df_max['pressure_msl']).clip(lower=0).fillna(0)

df_max['label'] = 0
for start_str, end_str in lade_ereignisse():
    mask = (df_max['time'] >= (pd.to_datetime(start_str) - timedelta(hours=6))) & (df_max['time'] <= pd.to_datetime(end_str))
    df_max.loc[mask, 'label'] = 1

df_max['datum'] = df_max['time'].dt.strftime('%Y-%m-%d')
df_daily = df_max.groupby('datum').agg({
    'rain_1h': 'max', 'rain_3h': 'max', 'rain_6h': 'max',
    'soil_moisture_0': 'max', 'soil_moisture_7': 'max', 'runoff_index': 'max',
    'wind_gusts_max': 'max', 'pressure_drop_3h': 'max', 'label': 'max'
}).reset_index()

df_daily.to_csv(CSV_PATH, index=False)
print(f"Erfolg! {len(df_daily)} Tage mit {len(df_daily.columns)-2} Features exportiert.")
