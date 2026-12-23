#!/usr/bin/env python3
"""USV-Webseite: liest die USV-Werte aus der HA-Datenbank (nur lesend), verschluesselt sie und laedt sie zu GitHub.

  python3 usv_web.py --passwort   Passwort festlegen (einmalig, im SSH-Terminal)
  python3 usv_web.py --pruefen    zeigt, welche Werte gefunden werden (laedt nichts hoch)
  python3 usv_web.py              verschluesseln und hochladen (macht Home Assistant alle 2 Minuten)

Hochgeladen wird nur Verschluesseltes (AES-256-GCM), auf den Branch "usv-daten" mit immer genau einem Commit."""
import base64, getpass, hashlib, json, os, secrets, sqlite3, sys, time, urllib.error, urllib.request

ORDNER = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.environ.get("USV_CONFIG") or os.path.dirname(ORDNER)      # /config bzw. /homeassistant
SCHLUESSEL = os.path.join(ORDNER, "schluessel.json")
ARCHIV = os.path.join(ORDNER, "ausfaelle.json")
API = os.environ.get("USV_API") or "https://api." + "github.com"
BRANCH, DATEI = "usv-daten", "usv.json"
RUNDEN = 1_000_000
STROMPREIS = 0.35                                                     # Euro je kWh, hier anpassen
SCHRITT, PUNKTE = 600, 144                                            # 24 Stunden in 10-Minuten-Werten

SENSOREN = {
    "status": "sensor.usv_statusdaten", "soc": "sensor.usv_batterie_ladung", "last": "sensor.usv_last",
    "u": "sensor.usv_eingangsspannung", "uAus": "sensor.usv_ausgangsspannung", "f": "sensor.usv_ausgangsfrequenz",
    "batU": "sensor.usv_batteriespannung", "batLeer": "sensor.usv_niedrige_batteriespannung", "batVoll": "sensor.usv_hohe_batteriespannung",
    "w": "sensor.usv_verbrauch_leistung", "a": "sensor.usv_verbrauch_stromstarke",
    "std": "sensor.usv_betriebsstunden", "akkuStd": "sensor.usv_stunden_auf_akku", "ausfaelle": "counter.usv_stromausfalle",
    "ausWh": "sensor.usv_ausfall_verbrauch", "entnahme": "sensor.usv_akku_entnahme",
    "alarme": "sensor.usv_alarme", "piepser": "sensor.usv_piepser_status", "typ": "sensor.usv_usv_typ",
}
TEXTE = {"status", "alarme", "piepser", "typ"}


def json_lesen(pfad, ersatz=None):
    try:
        with open(pfad, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return ersatz


def json_schreiben(pfad, daten):
    tmp = pfad + ".tmp"
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(daten, f, ensure_ascii=False)
    os.replace(tmp, pfad)


def zahl(wert):
    try:
        x = float(wert)
        return x if x == x and abs(x) != float("inf") else None
    except (TypeError, ValueError):
        return None


class Datenbank:
    """Verlauf aus der HA-Datenbank. Aktuelle Werte kommen, wenn vorhanden, direkt aus HA (--werte):
    HA loescht Eintraege nach etwa 10 Tagen auch dann, wenn sich ein Wert so lange nicht geaendert hat."""
    def __init__(self, pfad, direkt=None):
        self.direkt = direkt or {}
        self.con = sqlite3.connect(f"file:{pfad}?mode=ro", uri=True, timeout=20)
        self.ids = dict(self.con.execute("SELECT entity_id, metadata_id FROM states_meta"))

    def aktuell(self, entity):
        """(Zustand, Einheit) des letzten Eintrags oder (None, None)"""
        if entity in self.direkt:
            wert, einheit = self.direkt[entity]
            return (None, None) if wert in ("unknown", "unavailable", "") else (wert, einheit)
        zeile = self.con.execute(
            "SELECT s.state, a.shared_attrs FROM states s LEFT JOIN state_attributes a ON a.attributes_id = s.attributes_id "
            "WHERE s.metadata_id = ? ORDER BY s.last_updated_ts DESC LIMIT 1", (self.ids.get(entity),)).fetchone()
        if not zeile or zeile[0] in (None, "unknown", "unavailable", ""):
            return None, None
        return zeile[0], json.loads(zeile[1] or "{}").get("unit_of_measurement")

    def verlauf(self, entity, seit, ersatz_ab=None):
        """Zustandswechsel ab 'seit', davor der zuletzt gueltige Eintrag. Ohne Eintraege gilt der aktuelle Wert ab ersatz_ab."""
        mid = self.ids.get(entity)
        davor = self.con.execute("SELECT last_updated_ts, state FROM states WHERE metadata_id = ? AND last_updated_ts < ? "
                                 "ORDER BY last_updated_ts DESC LIMIT 1", (mid, seit)).fetchall()
        zeilen = davor + self.con.execute("SELECT last_updated_ts, state FROM states WHERE metadata_id = ? AND last_updated_ts >= ? "
                                          "ORDER BY last_updated_ts", (mid, seit)).fetchall()
        return zeilen or ([(ersatz_ab or seit, self.direkt[entity][0])] if entity in self.direkt else [])


def abschnitte(zeilen, ende):
    for i, (t, wert) in enumerate(zeilen):
        yield t, zeilen[i + 1][0] if i + 1 < len(zeilen) else ende, wert


def tagesverlauf(zeilen, jetzt, mindestens=None):
    """Zeitgewichtete 10-Minuten-Mittel und Kennzahlen; Luecken bleiben None.
    Werte unter 'mindestens' (Netzspannung im Ausfall) zaehlen nicht zum Mittel, sondern werden in 'aus' markiert."""
    start = jetzt - SCHRITT * PUNKTE
    summe, dauer, aus, werte = [0.0] * PUNKTE, [0.0] * PUNKTE, [0] * PUNKTE, []
    for a, b, wert in abschnitte(zeilen, jetzt):
        x, a, b = zahl(wert), max(a, start), min(b, jetzt)
        if x is None or b <= a:
            continue
        gueltig = mindestens is None or x >= mindestens
        if gueltig:
            werte.append(x)
        while a < b:
            i = min(int((a - start) // SCHRITT), PUNKTE - 1)
            bis = b if i == PUNKTE - 1 else min(b, start + (i + 1) * SCHRITT)
            if bis <= a:
                break
            if gueltig:
                summe[i] += x * (bis - a)
                dauer[i] += bis - a
            else:
                aus[i] = 1
            a = bis
    gesamt = sum(dauer)
    return {"punkte": [round(s / d, 1) if d > 30 else None for s, d in zip(summe, dauer)], "stunden": round(gesamt / 3600, 1), "aus": aus,
            "min": min(werte, default=None), "max": max(werte, default=None),
            "mittel": round(sum(summe) / gesamt, 2) if gesamt else None}


def finde_ausfaelle(zeilen):
    """Zeitraeume auf Akku (OB). Funkluecken beenden einen Ausfall nicht."""
    liste, beginn = [], None
    for t, wert in zeilen:
        if wert in (None, "unknown", "unavailable", ""):
            continue
        akku = "OB" in wert.split()
        if akku and beginn is None:
            beginn = t
        elif not akku and beginn is not None:
            liste.append({"von": round(beginn), "bis": round(t)})
            beginn = None
    if beginn is not None:
        liste.append({"von": round(beginn), "bis": None})
    return liste


def wert_um(zeilen, t):
    letzter = None
    for zeit, wert in zeilen:
        if zeit > t:
            break
        letzter = zahl(wert) if zahl(wert) is not None else letzter
    return letzter


def ausfall_archiv(db, jetzt):
    """HA behaelt nur etwa 10 Tage, deshalb werden Ausfaelle dauerhaft in ausfaelle.json gesammelt"""
    archiv = json_lesen(ARCHIV) or {"beginn": None, "liste": []}
    status = db.verlauf(SENSOREN["status"], jetzt - 11 * 86400, jetzt)
    entnahme = db.verlauf(SENSOREN["entnahme"], jetzt - 11 * 86400)
    if status and archiv["beginn"] is None:
        archiv["beginn"] = round(status[0][0])
    for a in finde_ausfaelle(status):
        vorher, nachher = wert_um(entnahme, a["von"]), wert_um(entnahme, (a["bis"] or jetzt) + 70)
        a["wh"] = round(max(nachher - vorher, 0), 1) if None not in (vorher, nachher) else None
        # gleicher Ausfall = Beginn (fast) gleich oder innerhalb eines bekannten Ausfalls
        alt = next((x for x in archiv["liste"] if x["von"] - 5 <= a["von"] <= (x["bis"] or jetzt) + 5), None)
        if alt is None:
            archiv["liste"].append(a)
        elif a["von"] <= alt["von"] + 5:
            alt.update(bis=a["bis"], wh=a["wh"])
        else:
            alt["bis"] = a["bis"]
    archiv["liste"].sort(key=lambda x: x["von"])
    archiv["kwh"] = zaehle_energie(archiv, db, jetzt)
    json_schreiben(ARCHIV, archiv)
    return archiv


def zaehle_energie(archiv, db, jetzt):
    """Eigener Energiezaehler aus der gemessenen Leistung. Der Zaehler der Steckdose zeigt viel zu wenig (0,02 kWh nach 8 h mit 32 W)."""
    e = archiv.setdefault("energie", {"wh": 0.0, "bis": 0})
    for a, b, wert in abschnitte(db.verlauf(SENSOREN["w"], max(e["bis"], jetzt - 11 * 86400)), jetzt):
        x, a, b = zahl(wert), max(a, e["bis"]), min(b, jetzt)
        if x is not None and b > a:
            e["wh"] += x * (b - a) / 3600
    e.update(wh=round(e["wh"], 4), bis=jetzt)
    return round(e["wh"] / 1000, 3)


def sammle(jetzt, direkt=None):
    db = Datenbank(os.path.join(CONFIG, "home-assistant_v2.db"), direkt)
    werte, fehlt = {}, [e for e in SENSOREN.values() if e not in (direkt or db.ids)]
    for name, entity in SENSOREN.items():
        roh, einheit = db.aktuell(entity)
        werte[name] = roh if name in TEXTE else zahl(roh)
        if werte[name] is not None and name == "a" and einheit == "mA":
            werte[name] = werte[name] / 1000
        if isinstance(werte[name], float):
            werte[name] = round(werte[name], 3)
    seit, archiv = jetzt - SCHRITT * PUNKTE, ausfall_archiv(db, jetzt)
    werte["kwh"] = archiv["kwh"]
    return {"v": 1, "t": round(jetzt), "werte": werte, "preis": STROMPREIS, "beginn": archiv["beginn"], "ausfaelle": archiv["liste"][-200:],
            "watt": tagesverlauf(db.verlauf(SENSOREN["w"], seit), jetzt), "volt": tagesverlauf(db.verlauf(SENSOREN["u"], seit), jetzt, 150)}, fehlt


def verschluessle(daten):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM       # in Home Assistant enthalten
    s = json_lesen(SCHLUESSEL)
    if not s:
        raise SystemExit("Noch kein Passwort festgelegt. Bitte zuerst im SSH-Terminal: python3 usv_web.py --passwort")
    iv = secrets.token_bytes(12)
    inhalt = AESGCM(base64.b64decode(s["schluessel"])).encrypt(iv, json.dumps(daten, separators=(",", ":")).encode(), None)
    return {"v": 1, "salz": s["salz"], "runden": s["runden"], "iv": base64.b64encode(iv).decode(), "daten": base64.b64encode(inhalt).decode()}


def zugang():
    """Repo und Token aus der Unwetter-KI-Integration (dort bereits eingetragen)"""
    for e in json_lesen(os.path.join(CONFIG, ".storage", "core.config_entries"))["data"]["entries"]:
        if e.get("domain") == "unwetter_ki" and e["data"].get("github_token") and e["data"].get("github_repo"):
            return e["data"]["github_repo"], e["data"]["github_token"]
    raise SystemExit("Kein GitHub-Zugang in der Unwetter-KI-Integration gefunden")


def github(methode, pfad, token, daten=None):
    anfrage = urllib.request.Request(API + pfad, method=methode, data=json.dumps(daten).encode() if daten else None, headers={
        "Authorization": f"token {token}", "Accept": "application/vnd.github+json", "User-Agent": "usv-web", "Content-Type": "application/json"})
    with urllib.request.urlopen(anfrage, timeout=15) as antwort:
        return json.loads(antwort.read() or "{}")


def lade_hoch(umschlag):
    repo, token = zugang()
    baum = github("POST", f"/repos/{repo}/git/trees", token, {"tree": [{"path": DATEI, "mode": "100644", "type": "blob", "content": json.dumps(umschlag)}]})
    commit = github("POST", f"/repos/{repo}/git/commits", token, {"message": "USV", "tree": baum["sha"], "parents": []})
    try:
        github("PATCH", f"/repos/{repo}/git/refs/heads/{BRANCH}", token, {"sha": commit["sha"], "force": True})
    except urllib.error.HTTPError as err:
        if err.code not in (404, 422):
            raise
        github("POST", f"/repos/{repo}/git/refs", token, {"ref": f"refs/heads/{BRANCH}", "sha": commit["sha"]})


def passwort_festlegen():
    print("Passwort fuer die USV-Webseite (mindestens 14 Zeichen).")
    print("Einfach nur Enter druecken: Ich denke mir ein sicheres aus.")
    p = getpass.getpass("Passwort (bleibt unsichtbar): ")
    if not p:
        zeichen = "abcdefghjkmnpqrstuvwxyz23456789"
        p = "-".join("".join(secrets.choice(zeichen) for _ in range(5)) for _ in range(4))
        print(f"\nDein Passwort: {p}\nJetzt im Passwort-Manager speichern, es wird nicht noch einmal angezeigt.\n")
    elif len(p) < 14:
        raise SystemExit("Zu kurz: mindestens 14 Zeichen. Nichts geaendert.")
    elif getpass.getpass("Noch einmal: ") != p:
        raise SystemExit("Die beiden Eingaben sind verschieden. Nichts geaendert.")
    salz = secrets.token_bytes(16)
    k = hashlib.pbkdf2_hmac("sha256", p.encode(), salz, RUNDEN, 32)
    json_schreiben(SCHLUESSEL, {"salz": base64.b64encode(salz).decode(), "runden": RUNDEN, "schluessel": base64.b64encode(k).decode()})
    print("Gespeichert. Das Passwort selbst liegt nirgends auf dem Pi, nur der daraus berechnete Schluessel.")


def main():
    if "--passwort" in sys.argv:
        return passwort_festlegen()
    direkt = None
    if "--werte" in sys.argv:                                         # Base64-JSON: [[entity_id, Zustand, Einheit], ...]
        direkt = {e: (w, einheit) for e, w, einheit in json.loads(base64.b64decode(sys.argv[sys.argv.index("--werte") + 1]))}
    daten, fehlt = sammle(time.time(), direkt)
    if "--pruefen" in sys.argv:
        for name, wert in daten["werte"].items():
            sensor = SENSOREN.get(name, "Energie gesamt (selbst gezaehlt, kWh)")
            print(f"{sensor:45} {'FEHLT IN HA' if sensor in fehlt else wert}")
        return print(f"Verlauf: Verbrauch {daten['watt']['stunden']} h, Netzspannung {daten['volt']['stunden']} h, Ausfaelle: {len(daten['ausfaelle'])}")
    lade_hoch(verschluessle(daten))
    print(f"USV-Daten hochgeladen, {len(fehlt)} Sensoren fehlen")


if __name__ == "__main__":
    main()
