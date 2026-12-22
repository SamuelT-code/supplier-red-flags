import numpy as np
import pytest

from effects import compare, fit


def draw(n=4000, seed=1):
    rng = np.random.default_rng(seed)
    z = rng.random(n) < 0.5
    flag = rng.random(n) < np.where(z, 0.8, 0.2)
    # only z matters, the flag just travels with it
    y = rng.random(n) < np.where(z, 0.6, 0.2)
    return flag, z, y


def test_without_covariates_it_gives_the_plain_shares():
    flag, _, y = draw()
    r = compare(flag, y, np.arange(len(y)))
    assert r["with"] == pytest.approx(y[flag].mean()) and r["without"] == pytest.approx(y[~flag].mean())
    assert r["difference"] == pytest.approx(r["with"] - r["without"])
    se = np.sqrt(y[flag].var() / flag.sum() + y[~flag].var() / (~flag).sum())
    assert (r["difference_high"] - r["difference_low"]) / 3.92 == pytest.approx(se, rel=0.02)
    assert r["ratio_low"] < r["ratio"] < r["ratio_high"]


def test_adjusting_removes_an_effect_that_belongs_to_something_else():
    flag, z, y = draw()
    assert compare(flag, y, np.arange(len(y)))["difference"] > 0.15
    adjusted = compare(flag, y, np.arange(len(y)), z[:, None])
    assert adjusted["difference_low"] < 0 < adjusted["difference_high"]


def test_copies_at_one_address_do_not_count_as_new_evidence():
    flag, z, y = draw()
    one = compare(flag, y, np.arange(len(y)), z[:, None])
    twice = compare(np.tile(flag, 2), np.tile(y, 2), np.tile(np.arange(len(y)), 2), np.tile(z, 2)[:, None])
    width = lambda r: r["difference_high"] - r["difference_low"]
    assert width(twice) == pytest.approx(width(one), rel=0.01)


def test_fit_matches_scikit_learn():
    from sklearn.linear_model import LogisticRegression
    flag, z, y = draw()
    X = np.column_stack([np.ones(len(y)), flag, z]).astype(float)
    beta, _ = fit(X, y.astype(float), np.arange(len(y)))
    sk = LogisticRegression(alpha=0, fit_intercept=False, tol=1e-10, max_iter=1000).fit(X, y)
    assert beta == pytest.approx(sk.coef_[0], abs=1e-4)
