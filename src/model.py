"""Rank companies by their chance of closing: a count of flags, a regression on the flags, or boosted trees.

    python src/model.py choose    # cross-validation on the training companies only
    python src/model.py test      # scores the choice on the test companies
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from flags import flag_table, study
from metrics import auc, calibration, capture, intervals

NUMBERS = ["age", "capital", "charges", "officers", "days_overdue", "at_address", "former_names"]
KINDS = ["auditor", "division", "company_type", "in_sgd"]
NO_LONGER_PUBLISHED = ["capital", "charges", "auditor", "in_sgd"]
SETTINGS = [{"max_leaf_nodes": leaves, "learning_rate": rate} for leaves in (15, 63) for rate in (0.05, 0.1)]
MIN_GAIN = 0.01
CHOICE, RESULTS = Path("reports/choice.json"), Path("reports/test_results.json")


def split(d, share=0.3, seed=42):
    """Two masks, training and test. Companies at one address stay together, suppliers are in neither."""
    addresses = np.sort(d.address_id.unique())
    held_out = np.random.default_rng(seed).choice(addresses, int(share * len(addresses)), replace=False)
    in_test = d.address_id.isin(held_out)
    return ~in_test & ~d.supplier, in_test & ~d.supplier


def features(d, version="full"):
    if version == "one download":
        # today's values of the same companies, which is all a single copy of the register has
        d = d.assign(**{c: d[f"{c}_now"] for c in ("officers", "days_overdue", "at_address", "division", "former_names")})
    X = d[NUMBERS + KINDS].astype({c: str for c in KINDS}).astype({c: "category" for c in KINDS})
    return X if version == "full" else X.drop(columns=NO_LONGER_PUBLISHED)


def fit_boosting(X, y, settings):
    return HistGradientBoostingClassifier(max_iter=200, min_samples_leaf=50, early_stopping=False, random_state=42, **settings).fit(X, y)


def fit_logistic(F, y):
    return LogisticRegression(alpha=0).fit(F, y)


def predict(model, X):
    return model.predict_proba(X)[:, 1]


def fold_auc(fit, X, y, groups):
    return [auc(y.iloc[b], predict(fit(X.iloc[a], y.iloc[a]), X.iloc[b])) for a, b in GroupKFold(5).split(X, y, groups)]


def simplest_good_enough(scores):
    best = "count"
    for name in ("logistic", "boosting"):
        if scores[name] - scores[best] >= MIN_GAIN - 1e-12:
            best = name
    return best


def choose(d):
    d = d[split(d)[0]]
    F, X = flag_table(d), features(d)
    folds = list(GroupKFold(5).split(F, d.closed, d.address_id))
    rows = {"count": [auc(d.closed.iloc[b], F.iloc[b].sum(axis=1)) for _, b in folds],
            "logistic": fold_auc(fit_logistic, F, d.closed, d.address_id)}
    grid = [fold_auc(lambda A, y, s=s: fit_boosting(A, y, s), X, d.closed, d.address_id) for s in SETTINGS]
    best = int(np.argmax([np.mean(g) for g in grid]))
    rows["boosting"] = grid[best]
    means = {k: float(np.mean(v)) for k, v in rows.items()}
    return {"companies": len(d), "cv_auc": means, "cv_folds": rows, "settings": SETTINGS[best],
            "grid": [{**s, "auc": float(np.mean(g))} for s, g in zip(SETTINGS, grid)], "main": simplest_good_enough(means)}


def scores_for(train, new, settings):
    """Score of every model for the companies in `new`, trained on `train`."""
    F, G = flag_table(train), flag_table(new)
    out = {"count": G.sum(axis=1).to_numpy(float), "logistic": predict(fit_logistic(F, train.closed), G)}
    for name, version in (("boosting", "full"), ("published columns", "published"), ("one download", "one download")):
        out[name] = predict(fit_boosting(features(train, version), train.closed, settings), features(new, version))
    return out


def evaluate(d, choice):
    train, test = split(d)
    d_test = d[test]
    y, groups = d_test.closed.to_numpy(), d_test.address_id.to_numpy()
    scores = scores_for(d[train], d_test, choice["settings"])
    measures = {"auc": auc, "top_10": lambda y, s, w=None: capture(y, s, 0.1, w), "top_20": lambda y, s, w=None: capture(y, s, 0.2, w)}
    out = {"companies": len(d_test), "closed": float(y.mean()), "models": {k: {} for k in scores}}
    for m, fn in measures.items():
        ranges = intervals(scores, y, groups, fn)
        for k, s in scores.items():
            out["models"][k] |= {m: fn(y, s), f"{m}_interval": ranges[k]}
    out["calibration"] = calibration(y, scores[choice["main"]]).to_dict("records")
    return out


if __name__ == "__main__":
    companies = study(pd.read_parquet("data/companies.parquet"))
    if sys.argv[1] == "choose":
        result, path = choose(companies), CHOICE
    else:
        result, path = evaluate(companies, json.loads(CHOICE.read_text())), RESULTS
    path.write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))
