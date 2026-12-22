"""E10 (Testplan): Webseiten-Wächter. Läuft alle 15 Min. bei GitHub (Actions), nie auf dem Pi.
Prüft die öffentliche Webseite und ihre status.json. Schlägt fehl (-> GitHub schickt Michael eine Mail),
wenn die Seite nicht lädt oder die Daten 45 bis 105 Min. alt sind. Danach still, damit keine Mail-Flut entsteht
(Pi-Ausfälle meldet zusätzlich healthchecks.io)."""
import json, sys, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

BASIS = "https://micabu.github.io/suenzhausen-wetter/"
WARN_AB, STILL_AB = 45, 105  # Minuten


def lade(url):
    req = urllib.request.Request(url, headers={"User-Agent": "webseiten-waechter", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read()


def alter_min(status, jetzt):
    ts = datetime.fromisoformat(status["timestamp_iso"])
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=ZoneInfo("Europe/Berlin"))  # HA schreibt Ortszeit ohne Zone
    return (jetzt - ts).total_seconds() / 60


def bewerte(seite_ok, status, jetzt):
    """Gibt (fehler, text) zurück."""
    if not seite_ok:
        return True, "Webseite lädt nicht."
    try:
        a = alter_min(status, jetzt)
    except Exception as err:
        return True, f"status.json unlesbar: {err}"
    if WARN_AB <= a < STILL_AB:
        return True, f"Keine neuen Daten seit {a:.0f} Minuten (Stand {status.get('aktualisiert')})."
    return False, f"ok, Daten {a:.0f} Minuten alt (Stand {status.get('aktualisiert')})."


def main():
    jetzt = datetime.now(timezone.utc)
    try:
        seite_ok = lade(BASIS)[0] == 200
        status = json.loads(lade(BASIS + "status.json?t=" + str(int(jetzt.timestamp())))[1])
    except Exception as err:
        seite_ok, status = False, {}
        print(f"Abruf fehlgeschlagen: {err}")
    fehler, text = bewerte(seite_ok, status, jetzt)
    print(("FEHLER: " if fehler else "") + text)
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
