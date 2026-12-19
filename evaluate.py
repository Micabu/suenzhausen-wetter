#!/usr/bin/env python3
"""Gütetest: python evaluate.py daten.csv [Blocklänge, Standard 7] [Name, z. B. Sturm]"""
import sys
import numpy as np
from train import load, fit

def cross_predict(X, y, block):
    p = np.empty(len(y))
    for start in range(0, len(y), block):
        test = np.zeros(len(y), bool)
        test[start:start + block] = True
        Xt, yt = X[~test], y[~test]
        mean, scale = Xt.mean(0), Xt.std(0)
        scale[scale == 0] = 1
        coef, b = fit((Xt - mean) / scale, yt)
        z = (X[test] - mean) / scale @ coef + b
        p[test] = 0.5 * (1 + np.tanh(0.5 * z))
    return p

def auc(p, y):
    diff = p[y == 1][:, None] - p[y == 0][None, :]
    return (diff > 0).mean() + 0.5 * (diff == 0).mean()

def main(path, block=7, name=""):
    _, X, y = load(path)
    pos = int(y.sum())
    p = cross_predict(X, y, int(block))
    a = auc(p, y)
    if name:  # Kopfzeile "Sturm: AUC 0.83" für Lern-Log/Lern-Archiv
        print(f"{name}: AUC {a:.2f} ({pos} kritische Tage)")
    print(f"{len(y)} Tage, {pos} kritisch, AUC {a:.2f} (0.5 = Zufall, 1.0 = perfekt)\n")
    print("Schwelle  erkannt     verpasst  Fehlalarme")
    for t in range(10, 100, 10):
        alarm = p >= t / 100
        hit = int((alarm & (y == 1)).sum())
        false = int((alarm & (y == 0)).sum())
        print(f"{t:>6} %  {hit:>3} von {pos:<3} {pos - hit:>8}  {false:>10}")
    if pos < 20:
        print(f"\nAchtung: Nur {pos} kritische Tage, die Zahlen sind sehr unsicher.")
    return a, pos

if __name__ == "__main__":
    main(*sys.argv[1:4])
