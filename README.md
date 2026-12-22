# 🌊 Unwetter-Wächter Sünzhausen – Live-Web-App & PWA (v2.9.x)

Öffentliches Nachbarschafts-Dashboard für Sünzhausen / Freising. Die Daten kommen alle 10 Minuten von der Home-Assistant-Integration [ha-unwetter-ki](https://github.com/Micabu/ha-unwetter-ki).

> Privates Projekt ohne Gewähr. Ersetzt keine amtlichen Warnungen. Bei Gefahr: 112.

## ✨ Funktionen
- **Gefahrenampel Grün / Gelb / Orange / Rot** mit KI-Begründung und Handlungshinweis; bei veralteten Daten (> 30 min) grau, dazu blinkt „Offline“ oben rot.
- **Modellvergleich:** ein Punkt je Wettermodell (ICON-D2, ECMWF, GFS): grün = einig, gelb = weicht ab, rot = Ausfall oder starke Abweichung.
- **Testbetrieb:** deutlicher Hinweis und kein Alarmton, wenn in Home Assistant der Testmodus läuft.
- **Kontrolllicht:** zeigt, ob Modell und echte Messung zusammenpassen.
- **Zulauf-Radar:** 9 Punkte im 5- und 15-km-Ring, gleichmäßig um das Dorf, Zulauf-Erkennung.
- **Live-Kontrollzentrum:** Karte mit allen Messpunkten, DWD-Station Weihenstephan und Pegeln, automatisch auf alle Punkte gezoomt. Punkte und Stationsliste sind verbunden (gleiche Farbe, Antippen markiert beides).
- **Infostation „Wetterdaten“:** alle Messwerte je Station und Quelle (Station, 9 Punkte, Modelle, Ensemble, Pegel, Warnungen, Systemstatus).
- **KI-Genauigkeit & Lern-Archiv:** Trefferquoten, Modellgüte, gelernte Schwellen und Gewichte im Zeitverlauf.
- **KI-Gefahrenindex, 7-Tage-Vorhersage** mit Treffsicherheit, Tagesdiagramm 1 h / 3 h, Boden- und Regenverlauf.
- **Pegel** Moosach, Glonn, Amper, Isar (HND Bayern) mit Wellen-Animation, **Nachbarkreis-Warnungen**.
- **Wissenschaftliche Dokumentation** (Methodik, Datenquellen, Validierung, Grenzen, Literatur) und **Rechtliches** (Impressum, Haftung, Datenschutz).
- **PWA** zum Installieren, Telegram-Warnkanal-Anleitung.
- Schriften, Karten- und Diagrammbibliothek werden aus `vendor/` ausgeliefert (keine Google-/CDN-Verbindung).

## Lizenz
MIT-Lizenz, siehe [LICENSE](LICENSE).

## USV-Monitor (`usv/`)

Passwortgeschützte Seite für die USV. `usv/pi/usv_web.py` läuft in Home Assistant (Paket `usv/pi/usv_web.yaml`), liest die USV-Werte nur lesend, verschlüsselt sie (AES-256-GCM, Schlüssel per PBKDF2 aus dem Passwort) und lädt sie auf den Branch `usv-daten` (immer genau ein Commit). Entschlüsselt wird erst im Browser. Passwort und Schlüssel liegen nie im Repo.
