#!/usr/bin/env python3
"""Training: python train.py daten.csv model.json  (Spalten: datum, Features..., label)"""
import csv, json, sys
import numpy as np
 
# v2.9.2 (Testplan M5/M6): Zeilen mit Lücken, NaN oder unmöglichen Werten überspringen statt abzubrechen
GRENZEN = {"rain": (0, 300), "soil": (0, 1), "wind": (0, 250), "pressure": (-60, 60), "runoff": (0, 1000), "convective": (0, 10000)}

def _ok(k, v):
    if not np.isfinite(v):
        return False
    for teil, (lo, hi) in GRENZEN.items():
        if k.startswith(teil):
            return lo <= v <= hi
    return abs(v) < 1e6

def load(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    names = [k for k in rows[0] if k not in ("datum", "time", "label")]
    X, y, weg = [], [], 0
    for r in rows:
        try:
            x, lab = [float(r[k]) for k in names], float(r["label"])
        except (TypeError, ValueError, KeyError):
            weg += 1; continue
        if lab not in (0.0, 1.0) or not all(_ok(k, v) for k, v in zip(names, x)):
            weg += 1; continue
        X.append(x); y.append(lab)
    if weg:
        print(f"Hinweis: {weg} fehlerhafte Zeile(n) übersprungen", file=sys.stderr)
    return names, np.array(X, dtype=float).reshape(-1, len(names)), np.array(y, dtype=float)
 
def fit(X, y, C=0.1, iters=100):
    n, pos = len(y), y.sum()
    if not 0 < pos < n:
        raise SystemExit("Labels brauchen beide Klassen (0 und 1).")
    s = C * np.where(y == 1, n / (2 * pos), n / (2 * (n - pos)))  # class_weight=balanced
    A = np.column_stack([X, np.ones(n)])
    reg = np.append(np.ones(X.shape[1]), 0.0)  # Intercept nicht regularisieren
 
    def loss(w):
        z = A @ w
        return s @ (np.logaddexp(0, z) - y * z) + 0.5 * reg @ w**2
 
    w = np.zeros(A.shape[1])
    for _ in range(iters):
        p = 0.5 * (1 + np.tanh(0.5 * (A @ w)))
        g = A.T @ (s * (p - y)) + reg * w
        H = (A.T * (s * p * (1 - p))) @ A + np.diag(reg + 1e-9)
        step, t = np.linalg.solve(H, g), 1.0
        while loss(w - t * step) > loss(w) and t > 1e-8:
            t /= 2
        w -= t * step
        if np.abs(t * step).max() < 1e-8:
            break
    return w[:-1], w[-1]
 
def main(src, dst):
    names, X, y = load(src)
    mean, scale = X.mean(0), X.std(0)
    scale[scale == 0] = 1
    coef, b = fit((X - mean) / scale, y)
    with open(dst, "w") as f:
        json.dump({"features": names, "mean": mean.tolist(), "scale": scale.tolist(),
                   "coef": coef.tolist(), "intercept": float(b)}, f, indent=1)
    print(f"{len(y)} Tage, {int(y.sum())} kritisch -> {dst}")
 
if __name__ == "__main__":
    main(*sys.argv[1:3])
