# 🌊 Unwetter-Wächter Sünzhausen – Webseite und App (v3.0.4)

Öffentliche Warnseite für Sünzhausen (Stadt Freising): **https://micabu.github.io/suenzhausen-wetter/**

Alle 10 Minuten berechnet ein Raspberry Pi mit Home Assistant die Lage und lädt das Ergebnis als `status.json` hierher. Gerechnet wird in der Integration [ha-unwetter-ki](https://github.com/Micabu/ha-unwetter-ki), dieses Repository zeigt es an und enthält die Trainingsprogramme der KI.

> Privates Projekt ohne Gewähr. Fehlalarme und verpasste Warnungen sind möglich. Es ersetzt keine amtlichen Warnungen (DWD WarnWetter, NINA). Bei Gefahr: 112.

## Neu in v3.0.4
- **Alarm-Bilanz:** Wann die Ampel auf Rot stand, was danach gemessen wurde, was falsch war und was verpasst wurde. Die Alarme bis 02.01.2027 stehen in `alarm_bilanz_start.json`, neue liefert der Wächter ab v3.0.4.

## Neu in v3.0.3
- **Alarm und Entwarnung mit Uhrzeit:** Neben „Warum diese Warnung?“ steht, wann der Alarm verschickt wurde, nach der Entwarnung 24 Stunden lang deren Zeit. Braucht den Wächter ab v3.0.3, vorher bleibt die Stelle leer.
- **Entwarnung geht nicht mehr verloren:** Ist Telegram gestört, wird sie nachgeholt.

## Neu in v3.0.2
- **Weniger Nachrichten bei langem Rot:** höchstens alle 2 Stunden eine stille Telegram-Nachricht, bei deutlich stärkerem Sturm sofort.

## Neu in v3.0.1
- **Echter Grund der Warnung:** Die Zeile „Grund“ steht ab Gelb ganz oben, bei Sturm mit Beginn und erwarteten Böen statt nur mit dem Wind der nächsten 3 Stunden.
- **Knopf „Warum diese Warnung?“:** Fenster mit Grund, amtlichen Warnungen, Böen und Regen für 12 Stunden, Ratschlägen je Gefahr und Entwarnung. Feste Textbausteine, keine Sprach-KI.

## Neu in v3.0.0
- **Lauter Alarm:** eine Anleitung für alles (`anmelden/`): Telegram-Warnkanal und lauter Alarm für iPhone (Bark) und Android (ntfy). Das Handy klingelt bei Rot auch, wenn es stumm ist.
- **Weniger unnötige Alarme:** Rot nur noch für den Ort und 5 km Umkreis, der 15-km-Ring ergibt höchstens Gelb.
- **Klarere Anzeige:** Bild für die jeweilige Gefahr, eigener Handlungssatz je Gefahr, ein Punkt je Wettermodell, „Offline“ blinkt rot.
- **Stationskarte** mit verbundener Liste aller Messstationen.
- **Erklärungen** zuerst in einfachen Worten, die Wissenschaft zum Aufklappen.
- **Willkommensfenster** beim ersten Besuch, später über das „?“ oben.
- **Vorschläge & Kritik:** neue Kachel, Nachricht an den Betreiber.

## Was die Seite zeigt
| Bereich | Inhalt |
|---|---|
| **Ampel** | Grün, Gelb, Orange (Waldbrand, Hitze) oder Rot mit Begründung; grau, wenn die Daten älter als 30 Minuten sind |
| **Warum diese Warnung?** | Ausführliche Erklärung bei Gelb, Orange und Rot |
| **Kontrolllicht** | Passen Vorhersage und Messung zusammen, liefern alle Dienste, passt die Farbe zu den Werten? |
| **360°-Radar** | 9 Punkte: Ort, 5-km-Ring und 15-km-Ring, mit Zulauf-Erkennung |
| **7-Tage-Vorhersage** | Tagesverlauf (1 h / 3 h), Sonne und Mond, Luftqualität und Pollen, Solarstrom-Schätzung, Ausblick auf morgen, Erklärbild |
| **KI-Genauigkeit und Lern-Archiv** | Trefferquoten, Modellgüte, gelernte Schwellen und Gewichte im Zeitverlauf |
| **Boden, Regen, Pegel** | Verläufe bis zu einem Jahr; Moosach, Glonn, Amper und Isar nur zur Information |
| **Warnungen** | Amtliche DWD-Warnungen für Freising und 5 Nachbarkreise |
| **Werkzeuge** | Warnton testen, Blitzkarte, Telegram-Kanal, lauter Alarm, alle Wetterdaten, Installation als App |

Bei eingeschaltetem Testmodus zeigt die Seite deutlich „TESTBETRIEB“ und gibt keinen Alarmton aus.

## Aufbau
| Datei | Aufgabe |
|---|---|
| `index.html` | Die ganze Webseite; Schriften, Karte und Diagramme liegen lokal in `vendor/` |
| `anmelden/` | Anmeldung für den lauten Alarm; überträgt selbst nichts, sondern übergibt an den Telegram-Bot |
| `status.json` | Aktuelle Lage, wird vom Pi alle 10 Minuten überschrieben (Commit „KI Update“) |
| `pipeline_wrapper.py`, `export_data.py`, `train.py`, `evaluate.py`, `station_boeen.py` | Nächtliches Training (03:00 Uhr) der Modelle für Flut, Sturm und Hagel, nur mit numpy und pandas |
| `backtest.py` | Rückwärtstest an sechs echten Ereignissen |
| `tools/webseiten_waechter.py` | GitHub Actions prüft regelmäßig, ob `status.json` aktuell ist |
| `usv/` | Passwortgeschützte Seite für die Notstrom-Batterie (siehe unten) |

## Sicherheit und Datenschutz
- Keine Cookies, kein Tracking. Beim Besuch speichert der Betreiber nichts.
- Eine Inhaltsrichtlinie (CSP) in `index.html` erlaubt nur bekannte Server. Ein neuer Datendienst muss dort eingetragen werden, sonst blockiert ihn der Browser.
- Geladene Daten werden vor der Anzeige entschärft (`ladeJson`/`saeubern`).
- Telegram-Kennungen, Alarm-Schlüssel und Passwörter gehören nie in dieses Repository.

Methodik, Datenquellen, Rückwärtstest, Grenzen und Literatur stehen auf der Webseite unter „Über die App & KI“, Lizenzen und Datenschutz unter „Rechtliches“.

## USV-Monitor (`usv/`)

Passwortgeschützte Seite für die USV. `usv/pi/usv_web.py` läuft in Home Assistant (Paket `usv/pi/usv_web.yaml`), liest die USV-Werte nur lesend, verschlüsselt sie (AES-256-GCM, Schlüssel per PBKDF2 aus dem Passwort) und lädt sie auf den Branch `usv-daten` (immer genau ein Commit). Entschlüsselt wird erst im Browser. Passwort und Schlüssel liegen nie im Repo.

## Lizenz
MIT-Lizenz, siehe [LICENSE](LICENSE).
