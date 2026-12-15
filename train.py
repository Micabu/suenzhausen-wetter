#!/usr/bin/env python3
"""Training: python train.py daten.csv model.json  (Spalten: datum, Features..., label)"""
import csv, json, sys
import numpy as np
 
def load(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    names = [k for k in rows[0] if k not in ("datum", "time", "label")]
    X = np.array([[float(r[k]) for k in names] for r in rows])
    y = np.array([float(r["label"]) for r in rows])
    return names, X, y
 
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
