"""Gemessene Tages-Höchstböen der DWD-Station Weihenstephan-Dürnast (05404) via Bright Sky.

Wird vom Nachttraining genutzt: Tage mit gemessener Böe >= STURM_TAG_KMH gelten als Sturmtag
(Lernbeispiel für das Sturm-Modell). Ergebnis wird in DATEN_DIR/station_boeen.json zwischengespeichert,
danach wird nur noch der fehlende Zeitraum (meist 1-2 Tage) nachgeladen.
"""
import json, os, urllib.request, urllib.parse
from datetime import date, timedelta

DATEN_DIR = os.environ.get("UNWETTER_DATEN_DIR", "/config/unwetter_ki_daten")
CACHE = os.path.join(DATEN_DIR, "station_boeen.json")
STATION = "05404"
STURM_TAG_KMH = 75.0  # ab Beaufort 9 (Sturm)
API = "https://api." + "brightsky.dev/weather"


def _lade_monat(von, bis, timeout=30):
    q = urllib.parse.urlencode({"dwd_station_id": STATION, "date": von.isoformat(),
                                "last_date": bis.isoformat(), "tz": "Europe/Berlin"})
    with urllib.request.urlopen(f"{API}?{q}", timeout=timeout) as r:
        daten = json.load(r)
    tage = {}
    for w in daten.get("weather", []):
        g = w.get("wind_gust_speed")
        if g is None:
            continue
        d = str(w.get("timestamp", ""))[:10]
        tage[d] = max(tage.get(d, 0.0), float(g))
    return tage


def lade(pfad=CACHE):
    try:
        return json.load(open(pfad, encoding="utf-8"))
    except Exception:
        return {}


def aktualisiere(von, bis, pfad=CACHE, abruf=_lade_monat, max_abrufe=90):
    """Füllt fehlende Tage zwischen von und bis (date). Fehler beim Abruf brechen nie das Training ab."""
    tage = lade(pfad)
    # die letzten 3 Tage immer neu holen (DWD liefert Messwerte teils verspätet nach)
    for d in list(tage):
        if d >= (bis - timedelta(days=3)).isoformat():
            tage.pop(d)
    start, abrufe = von, 0
    while start <= bis and abrufe < max_abrufe:
        ende = min(bis, start + timedelta(days=30))
        fehlt = any((start + timedelta(days=i)).isoformat() not in tage for i in range((ende - start).days + 1))
        if fehlt:
            abrufe += 1
            try:
                tage.update(abruf(start, ende + timedelta(days=1)))
            except Exception as e:
                print(f"Station-Böen {start}: kein Abruf ({e})")
                break
        start = ende + timedelta(days=1)
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    tmp = pfad + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(tage.items())), f)
    os.replace(tmp, pfad)
    return tage


def sturmtage(tage, schwelle=STURM_TAG_KMH):
    return {d for d, g in tage.items() if g >= schwelle}


if __name__ == "__main__":
    t = aktualisiere(date.today() - timedelta(days=40), date.today())
    print(f"{len(t)} Tage, {len(sturmtage(t))} Sturmtage >= {STURM_TAG_KMH} km/h")
