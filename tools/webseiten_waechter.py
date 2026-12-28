"""E10 (Testplan): Webseiten-Wächter bei GitHub (Actions), nie auf dem Pi. Geplant alle 15 Min., GitHub startet ihn aber nur
alle 3 bis 8 h. Darum meldet er bis 24 h nach dem Ausfall (vorher nur bis 105 Min., das traf fast nie). Zweites Netz: die
schnelle Prüfung macht ab v3.0.0 der Pi selbst (helpers.pruefe_webseite).
Prüft die öffentliche Webseite und ihre status.json. Schlägt fehl (-> GitHub schickt Michael eine Mail),
wenn die Seite nicht lädt oder die Daten 45 Min. bis 24 h alt sind. Danach still, damit keine Mail-Flut entsteht
(Pi-Ausfälle meldet zusätzlich healthchecks.io)."""
import json, sys, urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

BASIS = "https://micabu.github.io/suenzhausen-wetter/"
WARN_AB, STILL_AB = 45, 24 * 60  # Minuten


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
