import numpy as np
import pandas as pd
import pytest

from model import features, fit_boosting, predict, simplest_good_enough, split


def companies(n=2000, seed=0):
    rng = np.random.default_rng(seed)
    d = pd.DataFrame({
        "age": rng.uniform(0, 30, n), "capital": rng.choice([1.0, 1000.0, np.nan, 1e6], n), "in_sgd": rng.random(n) < 0.9,
        "charges": rng.integers(0, 3, n), "officers": rng.integers(1, 6, n), "days_overdue": rng.integers(-300, 300, n),
        "auditor": rng.choice(["none", "other", "Big 4"], n), "at_address": rng.integers(1, 100, n),
        "division": rng.choice(["46", "62", "70"], n), "general_trading": rng.random(n) < 0.2,
        "company_type": rng.choice(["private", "public"], n), "former_names": rng.integers(0, 2, n),
        "address_id": rng.integers(0, 700, n), "supplier": rng.random(n) < 0.05})
    for c in ("officers", "days_overdue", "at_address", "division", "former_names"):
        d[f"{c}_now"] = d[c].sample(frac=1, random_state=seed).to_numpy()
    d["closed"] = rng.random(n) < np.where(d.days_overdue > 30, 0.7, 0.2)
    return d


def test_an_address_is_never_on_both_sides_and_suppliers_are_on_neither():
    d = companies()
    train, test = split(d)
    assert not (train & test).any() and not (d.supplier & (train | test)).any()
    assert (train | test).sum() == (~d.supplier).sum()
    assert not set(d.address_id[train]) & set(d.address_id[test])
    assert test.sum() / (train | test).sum() == pytest.approx(0.3, abs=0.05)
    assert (split(d)[1] == test).all()


def test_versions_use_the_columns_they_claim():
    d = companies()
    full, published, download = (features(d, v) for v in ("full", "published", "one download"))
    assert {"capital", "charges", "auditor", "in_sgd"} <= set(full.columns)
    assert not {"capital", "charges", "auditor", "in_sgd"} & set(published.columns)
    assert list(published.columns) == list(download.columns)
    assert (published.officers == d.officers).all() and (download.officers == d.officers_now).all()


def test_boosting_learns_and_copes_with_an_unknown_industry():
    d = companies()
    train, test = split(d)
    model = fit_boosting(features(d, "full")[train], d.closed[train], {"max_leaf_nodes": 7, "learning_rate": 0.1})
    p = predict(model, features(d, "full")[test])
    late = d.days_overdue[test] > 30
    assert p[late].mean() - p[~late].mean() > 0.35
    odd = features(d.assign(division="99"), "full")[test]
    assert np.isfinite(predict(model, odd)).all()


@pytest.mark.parametrize("scores, winner", [
    ({"count": 0.700, "logistic": 0.705, "boosting": 0.709}, "count"),
    ({"count": 0.700, "logistic": 0.720, "boosting": 0.725}, "logistic"),
    ({"count": 0.700, "logistic": 0.720, "boosting": 0.740}, "boosting"),
    ({"count": 0.700, "logistic": 0.705, "boosting": 0.711}, "boosting"),
])
def test_a_heavier_model_has_to_earn_its_place(scores, winner):
    assert simplest_good_enough(scores) == winner
