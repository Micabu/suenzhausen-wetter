# 🌊 Unwetter-Wächter Sünzhausen – Live-Web-App & PWA (v2.6.0)

Öffentliches Nachbarschafts-Dashboard für Sünzhausen / Freising. Die Daten kommen alle 10 Minuten von der Home-Assistant-Integration [ha-unwetter-ki](https://github.com/Micabu/ha-unwetter-ki).

> Privates Projekt ohne Gewähr. Ersetzt keine amtlichen Warnungen. Bei Gefahr: 112.

## ✨ Funktionen
- **Gefahrenampel Grün / Gelb / Orange / Rot** mit KI-Begründung und Handlungshinweis; bei veralteten Daten (> 30 min) grau.
- **Kontrolllicht:** zeigt, ob Modell und echte Messung zusammenpassen.
- **Zulauf-Radar:** 9 Punkte in 5- und 15-km-Ring, Zulauf-Erkennung.
- **Live-Kontrollzentrum:** Karte mit allen Messpunkten, DWD-Station Weihenstephan und Pegeln, automatisch auf alle Punkte gezoomt.
- **Infostation „Wetterdaten“:** alle Messwerte je Station und Quelle (Station, 9 Punkte, Modelle, Ensemble, Pegel, Warnungen, Systemstatus).
- **KI-Gefahrenindex, 7-Tage-Vorhersage** mit Treffsicherheit, Tagesdiagramm 1 h / 3 h, Boden- und Regenverlauf.
- **Pegel** Moosach, Glonn, Amper, Isar (HND Bayern) mit Wellen-Animation, **Nachbarkreis-Warnungen**.
- **Wissenschaftliche Dokumentation** (Methodik, Datenquellen, Validierung, Grenzen, Literatur) und **Rechtliches** (Impressum, Haftung, Datenschutz).
- **PWA** zum Installieren, Telegram-Warnkanal-Anleitung.
- Schriften, Karten- und Diagrammbibliothek werden aus `vendor/` ausgeliefert (keine Google-/CDN-Verbindung).

## Lizenz
MIT-Lizenz, siehe [LICENSE](LICENSE).
