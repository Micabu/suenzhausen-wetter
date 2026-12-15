#!/usr/bin/env python3
"""Rückwärtstest: Hätte der Wächter bei echten Flut-Tagen gewarnt?

python backtest.py daten.csv [ereignisse.json]

- KI: Leave-one-event-out (das Ereignis ± 3 Tage wird beim Training ausgeblendet,
  die KI hat es also "nie gesehen").
- Regeln: dieselben Schwellen wie in der Komponente (Standardwerte).
- Vorlauf: Ampel am Vortag (D-1) = hätte es früher gewarnt?
Nur numpy/pandas.
"""
import json, sys
import numpy as np
import pandas as pd
from train import fit

EREIGNISSE = [  # (Name, Start, Ende) – auch nicht gelabelte Vergleichstage 2023
    ("Starkregen Aug 2023", "2023-08-04", "2023-08-06"),
    ("Unwetter Aug 2023", "2023-08-26", "2023-08-27"),
    ("Dauerregen Dez 2023", "2023-12-21", "2023-12-23"),
    ("Juni-Hochwasser 2024", "2024-05-31", "2024-06-04"),
    ("Starkregen Sep 2024 (1)", "2024-09-01", "2024-09-02"),
    ("Starkregen Sep 2024 (2)", "2024-09-23", "2024-09-24"),
]
S = {"boden_schwelle": 80.0, "regen_hinweis": 10.0, "regen_1h_alarm": 20.0, "regen_alarm": 28.0, "empfindlichkeit": 50.0,
     "dauerregen_hinweis": 30.0, "dauerregen_alarm": 45.0}
ALT = "--alt" in sys.argv  # alte Logik (Boden/0.42, ohne Dauerregen-Regel) zum Vergleich


def boden_pct(sm):
    """Wie in der Komponente: 0.15 m³/m³ = 0 % (trocken), 0.45 = 100 % (gesättigt). Alt: sm/0.42."""
    return min(100, max(0, round(sm / 0.42 * 100))) if ALT else min(100, max(0, round((sm - 0.15) / 0.30 * 100)))


def lade(pfad):
    d = pd.read_csv(pfad)
    d["datum"] = pd.to_datetime(d.pop("time") if "time" in d else d["datum"])
    feats = [c for c in d.columns if c not in ("datum", "label")]
    return d.sort_values("datum").reset_index(drop=True), feats


def ki_prob(d, feats, maske_test):
    """Trainiert ohne maske_test-Zeilen, liefert Wahrscheinlichkeit für alle Zeilen."""
    X, y = d[feats].to_numpy(float), d["label"].to_numpy(float)
    Xt, yt = X[~maske_test], y[~maske_test]
    mean, scale = Xt.mean(0), Xt.std(0)
    scale[scale == 0] = 1
    coef, b = fit((Xt - mean) / scale, yt)
    return 1 / (1 + np.exp(-((X - mean) / scale @ coef + b)))


def ampel(r1, r3, soil, risiko, r24=0.0):
    saett = boden_pct(soil)
    voll = saett >= S["boden_schwelle"]
    eff1 = 12.0 if voll else S["regen_1h_alarm"]
    eff3 = 18.0 if voll else S["regen_alarm"]
    dauer_rot = not ALT and voll and r24 >= S["dauerregen_alarm"]
    dauer_gelb = not ALT and voll and r24 >= S["dauerregen_hinweis"]
    if r1 >= eff1 or r3 >= eff3 or dauer_rot or (risiko >= 80 and (r3 >= 8 or r1 >= 5)):
        return "ROT", saett
    if r3 >= S["regen_hinweis"] or r1 >= 12 or dauer_gelb or risiko >= 70:
        return "GELB", saett
    return "GRUEN", saett


def bewerte(d, feats):
    d = d.copy()
    d["prob"] = np.nan
    for _, a, b in EREIGNISSE:
        m = (d.datum >= pd.Timestamp(a) - pd.Timedelta(days=3)) & (d.datum <= pd.Timestamp(b) + pd.Timedelta(days=3))
        p = ki_prob(d, feats, m.to_numpy())
        d.loc[m, "prob"] = p[m.to_numpy()]
    rest = d.prob.isna().to_numpy()
    d.loc[rest, "prob"] = ki_prob(d, feats, np.zeros(len(d), bool))[rest]
    d["risiko"] = (d.prob * 100 * S["empfindlichkeit"] / 50).clip(upper=100).round(1)
    erg = d.apply(lambda r: ampel(r.rain_1h, r.rain_3h, r.soil_moisture_0, r.risiko, r.get("rain_24h", 0.0)), axis=1)
    d["ampel"], d["boden_pct"] = [e[0] for e in erg], [e[1] for e in erg]
    return d


def main(pfad="daten.csv"):
    d, feats = lade(pfad)
    d = bewerte(d, feats)
    print("Ereignis                  Tag         1h    3h  Boden  KI%   Ampel  (Vortag)")
    for name, a, b in EREIGNISSE:
        for i in d.index[(d.datum >= a) & (d.datum <= b)]:
            r, v = d.loc[i], d.loc[i - 1] if i > 0 else d.loc[i]
            print(f"{name[:24]:<25} {r.datum:%Y-%m-%d} {r.rain_1h:5.1f} {r.rain_3h:5.1f} {r.boden_pct:5}% {r.risiko:5.0f}  {r.ampel:<5}  ({v.ampel})")
    jahre = (d.datum.max() - d.datum.min()).days / 365.25
    ohne = d[d.label == 0]
    print(f"\nTage ohne Ereignis ({len(ohne)}, {jahre:.1f} Jahre): "
          f"ROT {int((ohne.ampel == 'ROT').sum())} ({(ohne.ampel == 'ROT').sum() / jahre:.1f}/Jahr), "
          f"GELB {int((ohne.ampel == 'GELB').sum())} ({(ohne.ampel == 'GELB').sum() / jahre:.1f}/Jahr)")
    print("Hinweis: Tageswerte = Modell-Maxima desselben Tages (keine echte Vorhersage, kein Radar, keine DWD-Warnung).")


if __name__ == "__main__":
    main(*[a for a in sys.argv[1:2] if not a.startswith("--")])
