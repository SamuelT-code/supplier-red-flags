"""Rank companies by their chance of closing: a count of flags, a regression on the flags, or boosted trees.

    python src/model.py choose    # cross-validation on the training companies only
    python src/model.py test      # scores the choice on the test companies
    python src/model.py save      # keeps the two models for the app
"""
import hashlib
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.model_selection import GroupKFold

from flags import flag_table, study
from metrics import calibration, intervals, measures

NUMBERS = ["age", "capital", "charges", "officers", "days_overdue", "at_address", "former_names"]
KINDS = ["auditor", "division", "company_type", "in_sgd"]
NO_LONGER_PUBLISHED = ["capital", "charges", "auditor", "in_sgd"]
# today's values of the same companies: all that a single copy of the register has, and the one that gives the outcome away
TODAY = {"one download": ["officers", "days_overdue", "at_address", "division", "former_names"], "due date only": ["days_overdue"]}
GRIDS = {
    "closed": [{"max_leaf_nodes": leaves, "learning_rate": rate, "max_iter": 200, "min_samples_leaf": 50}
               for leaves in (15, 63) for rate in (0.05, 0.1)],
    # rare, and the expected number has to be right, so smaller trees and the choice is made on log loss
    "forced": [{"max_leaf_nodes": leaves, "learning_rate": 0.05, "max_iter": trees, "min_samples_leaf": 200}
               for leaves in (7, 15) for trees in (100, 200)],
}
MIN_GAIN = 0.01
CHOICE, RESULTS = Path("reports/choice.json"), Path("reports/test_results.json")
MODELS = Path(__file__).parents[1] / "models"


def split(d):
    """Two masks, training and test. Suppliers are in neither."""
    return ~d.held_out & ~d.supplier, d.held_out & ~d.supplier


def features(d, version="full"):
    d = d.assign(**{c: d[f"{c}_now"] for c in TODAY.get(version, [])})
    X = d[NUMBERS + KINDS].astype({c: str for c in KINDS}).astype({c: "category" for c in KINDS})
    return X if version == "full" else X.drop(columns=NO_LONGER_PUBLISHED)


def fit_boosting(X, y, settings):
    return HistGradientBoostingClassifier(early_stopping=False, random_state=42, **settings).fit(X, y)


def fit_logistic(F, y):
    return LogisticRegression(alpha=0).fit(F, y)


def predict(model, X):
    return model.predict_proba(X)[:, 1]


def cross_validate(fit, X, y, groups):
    p, folds = np.zeros(len(y)), []
    for a, b in GroupKFold(5).split(X, y, groups):
        p[b] = predict(fit(X.iloc[a], y.iloc[a]), X.iloc[b])
        folds.append(measures(y.iloc[b], p[b])["auc"])
    return {"auc": float(np.mean(folds)), "log_loss": float(log_loss(y, p)), "folds": folds}


def simplest_good_enough(scores):
    best = "count"
    for name in ("logistic", "boosting"):
        if scores[name] - scores[best] >= MIN_GAIN - 1e-12:
            best = name
    return best


def choose(d, outcome):
    d = d[split(d)[0]]
    F, X, y, groups = flag_table(d), features(d), d[outcome], d.address_id
    count = [measures(y.iloc[b], F.iloc[b].sum(axis=1))["auc"] for _, b in GroupKFold(5).split(F, y, groups)]
    logistic = cross_validate(fit_logistic, F, y, groups)
    grid = [{**s, **cross_validate(lambda A, b, s=s: fit_boosting(A, b, s), X, y, groups)} for s in GRIDS[outcome]]
    best = max(grid, key=lambda g: g["auc"]) if outcome == "closed" else min(grid, key=lambda g: g["log_loss"])
    means = {"count": float(np.mean(count)), "logistic": logistic["auc"], "boosting": best["auc"]}
    return {"companies": len(d), "cv_auc": means, "cv_folds": {"count": count, "logistic": logistic["folds"], "boosting": best["folds"]},
            "settings": {k: best[k] for k in GRIDS[outcome][0]}, "grid": [{k: v for k, v in g.items() if k != "folds"} for g in grid],
            "main": simplest_good_enough(means)}


def scores_for(train, new, outcome, settings):
    """Score of every model for the companies in `new`, trained on `train`."""
    F, G, y = flag_table(train), flag_table(new), train[outcome]
    out = {"count": G.sum(axis=1).to_numpy(float), "logistic": predict(fit_logistic(F, y), G)}
    for name, version in (("boosting", "full"), ("published columns", "published"), *((v, v) for v in TODAY)):
        out[name] = predict(fit_boosting(features(train, version), y, settings), features(new, version))
    return out


def evaluate(d, choice, outcome, reps=500):
    train, test = split(d)
    d_test = d[test]
    y = d_test[outcome].to_numpy()
    scores = scores_for(d[train], d_test, outcome, choice["settings"])
    ranges = intervals(scores, y, d_test.address_id.to_numpy(), reps)
    models = {k: {m: v for name, value in measures(y, s).items() for m, v in ((name, value), (f"{name}_interval", ranges[k][name]))}
              for k, s in scores.items()}
    return {"companies": len(d_test), "share": float(y.mean()), "models": models,
            "calibration": calibration(y, scores[choice["main"]]).to_dict("records")}


def save(d, choice, folder=MODELS):
    train, sums = d[split(d)[0]], {}
    for outcome in GRIDS:
        file = folder / f"{outcome}.joblib"
        joblib.dump(fit_boosting(features(train), train[outcome], choice[outcome]["settings"]), file, compress=3)
        sums[outcome] = hashlib.sha256(file.read_bytes()).hexdigest()
    (folder / "sha256.json").write_text(json.dumps(sums, indent=1) + "\n")


def load(outcome, folder=MODELS):
    file = folder / f"{outcome}.joblib"
    # a joblib file runs code when it is opened, so it has to be the one that was saved
    if hashlib.sha256(file.read_bytes()).hexdigest() != json.loads((folder / "sha256.json").read_text())[outcome]:
        raise SystemExit(f"{file} is not the saved model.")
    return joblib.load(file)


if __name__ == "__main__":
    companies = study(pd.read_parquet("data/companies.parquet"))
    if sys.argv[1] == "save":
        save(companies, json.loads(CHOICE.read_text()))
        sys.exit()
    if sys.argv[1] == "choose":
        path, result = CHOICE, {o: choose(companies, o) for o in GRIDS}
    else:
        chosen = json.loads(CHOICE.read_text())
        path, result = RESULTS, {o: evaluate(companies, chosen[o], o) for o in GRIDS}
    path.write_text(json.dumps(result, indent=1) + "\n")
    for o, r in result.items():
        print(o, json.dumps(r["cv_auc"] | {"main": r["main"], "settings": r["settings"]} if "cv_auc" in r else r["models"], indent=1))
