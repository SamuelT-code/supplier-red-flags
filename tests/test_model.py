import numpy as np
import pandas as pd
import pytest

from model import GRIDS, choose, evaluate, features, fit_boosting, load, predict, save, simplest_good_enough, split


def companies(n=2000, seed=0):
    rng = np.random.default_rng(seed)
    d = pd.DataFrame({
        "age": rng.uniform(0, 30, n), "capital": rng.choice([1.0, 1000.0, np.nan, 1e6], n), "in_sgd": rng.random(n) < 0.9,
        "charges": rng.integers(0, 3, n), "officers": rng.integers(1, 6, n), "days_overdue": rng.integers(-300, 300, n),
        "auditor": rng.choice(["none", "other", "Big 4"], n), "at_address": rng.integers(1, 100, n),
        "division": rng.choice(["46", "62", "70"], n), "general_trading": rng.random(n) < 0.2,
        "company_type": rng.choice(["private", "public"], n), "former_names": rng.integers(0, 2, n),
        "address_id": rng.integers(0, 700, n), "supplier": rng.random(n) < 0.05})
    d["held_out"] = d.address_id % 10 < 3
    for c in ("officers", "days_overdue", "at_address", "division", "former_names"):
        d[f"{c}_now"] = d[c].sample(frac=1, random_state=seed).to_numpy()
    d["closed"] = rng.random(n) < np.where(d.days_overdue > 30, 0.7, 0.2)
    d["forced"] = d.closed & (rng.random(n) < np.where(d.charges > 0, 0.5, 0.1))
    return d


def test_suppliers_are_on_neither_side():
    d = companies()
    train, test = split(d)
    assert not (train & test).any() and not (d.supplier & (train | test)).any()
    assert (train | test).sum() == (~d.supplier).sum()
    assert d.held_out[test].all() and not d.held_out[train].any()


def test_versions_use_the_columns_they_claim():
    d = companies()
    full, published, download = (features(d, v) for v in ("full", "published", "one download"))
    assert {"capital", "charges", "auditor", "in_sgd"} <= set(full.columns)
    assert not {"capital", "charges", "auditor", "in_sgd"} & set(published.columns)
    assert list(published.columns) == list(download.columns)
    assert (published.officers == d.officers).all() and (download.officers == d.officers_now).all()
    due = features(d, "due date only")
    assert (due.days_overdue == d.days_overdue_now).all()
    assert due.drop(columns="days_overdue").equals(published.drop(columns="days_overdue"))


def test_boosting_learns_and_copes_with_an_unknown_industry():
    d = companies()
    train, test = split(d)
    model = fit_boosting(features(d, "full")[train], d.closed[train], GRIDS["closed"][1])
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


@pytest.mark.parametrize("outcome, best", [("closed", lambda g: -g["auc"]), ("forced", lambda g: g["log_loss"])])
def test_each_outcome_has_its_own_grid_and_yardstick(outcome, best, monkeypatch):
    small = [{**s, "max_iter": 10} for s in GRIDS[outcome][:2]]
    monkeypatch.setitem(GRIDS, outcome, small)
    c = choose(companies(), outcome)
    assert [{k: g[k] for k in small[0]} for g in c["grid"]] == small
    assert c["settings"] == {k: v for k, v in min(c["grid"], key=best).items() if k in small[0]}


def test_evaluation_only_uses_test_companies():
    d = companies()
    r = evaluate(d, {"settings": {**GRIDS["closed"][0], "max_iter": 20}, "main": "boosting"}, "closed", reps=20)
    assert r["companies"] == split(d)[1].sum()
    assert set(r["models"]) == {"count", "logistic", "boosting", "published columns", "one download", "due date only"}
    m = r["models"]["boosting"]
    assert m["auc_interval"][0] < m["auc"] < m["auc_interval"][1] and m["auc"] > 0.7


def test_a_saved_model_is_only_loaded_if_nothing_changed(tmp_path):
    d = companies()
    choice = {o: {"settings": {**GRIDS[o][0], "max_iter": 5}} for o in GRIDS}
    save(d, choice, tmp_path)
    X = features(d[split(d)[1]])
    again = fit_boosting(features(d[split(d)[0]]), d.closed[split(d)[0]], choice["closed"]["settings"])
    assert (predict(load("closed", tmp_path), X) == predict(again, X)).all()
    (tmp_path / "forced.joblib").write_bytes(b"something else")
    with pytest.raises(SystemExit):
        load("forced", tmp_path)
