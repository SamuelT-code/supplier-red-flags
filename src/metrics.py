import numpy as np
import pandas as pd
from scipy.stats import chi2

Z = 1.96


def _by_score(y, score, w):
    """Weighted closings and others per distinct score, highest score first."""
    y = np.asarray(y, float)
    w = np.ones(len(y)) if w is None else w
    _, i = np.unique(-np.asarray(score), return_inverse=True)
    return np.bincount(i, w * y), np.bincount(i, w * (1 - y))


def auc(y, score, w=None):
    pos, neg = _by_score(y, score, w)
    below = neg.sum() - np.cumsum(neg) + neg / 2
    return float(pos @ below / (pos.sum() * neg.sum()))


def capture(y, score, share, w=None):
    """Share of all closings among the companies with the highest scores. Ties are split evenly."""
    pos, neg = _by_score(y, score, w)
    checked = np.cumsum(pos + neg)
    return float(np.interp(share * checked[-1], np.r_[0, checked], np.r_[0, np.cumsum(pos)]) / pos.sum())


def intervals(scores, y, groups, fn, reps=500, seed=42):
    """95% bootstrap intervals that keep or drop all companies at an address together."""
    _, g = np.unique(groups, return_inverse=True)
    rng = np.random.default_rng(seed)
    draws = {k: [] for k in scores}
    for _ in range(reps):
        w = rng.poisson(1, g.max() + 1)[g]
        for k, s in scores.items():
            draws[k].append(fn(y, s, w=w))
    return {k: [float(v) for v in np.percentile(d, [2.5, 97.5])] for k, d in draws.items()}


def calibration(y, p, bins=10):
    d = pd.DataFrame({"y": np.asarray(y, float), "p": np.asarray(p)})
    g = d.groupby(pd.qcut(d.p, bins, duplicates="drop"), observed=True)
    return pd.DataFrame({"companies": g.size(), "predicted": g.p.mean(), "observed": g.y.mean()}).reset_index(drop=True)


def wilson(hits, n):
    p, d = hits / n, 1 + Z**2 / n
    mid, half = p + Z**2 / (2 * n), Z * np.sqrt(p * (1 - p) / n + Z**2 / (4 * n**2))
    return max(0.0, float((mid - half) / d)), min(1.0, float((mid + half) / d))


def poisson_ratio(observed, expected):
    """Observed over expected, with an exact 95% interval for the observed count."""
    low = chi2.ppf(0.025, 2 * observed) / 2 if observed else 0.0
    return observed / expected, float(low) / expected, float(chi2.ppf(0.975, 2 * observed + 2) / 2) / expected
