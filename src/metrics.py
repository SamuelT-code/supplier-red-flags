import numpy as np
import pandas as pd
from scipy.stats import chi2

Z = 1.96


def _measures(rank, y, w):
    pos, neg = np.bincount(rank, w * y), np.bincount(rank, w * (1 - y))
    below = neg.sum() - np.cumsum(neg) + neg / 2
    checked, found = np.r_[0, np.cumsum(pos + neg)], np.r_[0, np.cumsum(pos)] / pos.sum()
    # companies with the same score share a place, so ties are split evenly
    return {"auc": float(pos @ below / (pos.sum() * neg.sum())),
            **{f"found_in_top_{k}": float(np.interp(k / 100 * checked[-1], checked, found)) for k in (10, 20)}}


def _rank(score):
    return np.unique(-np.asarray(score), return_inverse=True)[1]


def measures(y, score, w=None):
    """AUC, and the share of all closings among the 10% and 20% with the highest score."""
    return _measures(_rank(score), np.asarray(y, float), np.ones(len(y)) if w is None else w)


def intervals(scores, y, groups, reps=500, seed=42):
    """95% bootstrap intervals that keep or drop all companies at an address together."""
    _, g = np.unique(groups, return_inverse=True)
    y, ranks, rng = np.asarray(y, float), {k: _rank(s) for k, s in scores.items()}, np.random.default_rng(seed)
    draws = {k: [] for k in scores}
    for _ in range(reps):
        w = rng.poisson(1, g.max() + 1)[g]
        for k, r in ranks.items():
            draws[k].append(_measures(r, y, w))
    return {k: {m: [float(v) for v in np.percentile([d[m] for d in ds], [2.5, 97.5])] for m in ds[0]} for k, ds in draws.items()}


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
