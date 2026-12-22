import numpy as np
import pytest
from sklearn.metrics import roc_auc_score

from metrics import auc, calibration, capture, intervals, poisson_ratio, wilson


def draw(n=3000, seed=0):
    rng = np.random.default_rng(seed)
    score = rng.integers(0, 6, n) / 5
    return rng.random(n) < 0.1 + 0.6 * score, score


def test_auc_matches_scikit_learn_with_ties_and_weights():
    y, s = draw()
    w = np.random.default_rng(1).poisson(1, len(y))
    assert auc(y, s) == pytest.approx(roc_auc_score(y, s))
    assert auc(y, s, w) == pytest.approx(roc_auc_score(y, s, sample_weight=w))


def test_capture_splits_ties_evenly():
    y = np.array([1, 0, 1, 0, 1, 0, 0, 0, 0, 0])
    s = np.array([9, 9, 5, 5, 5, 5, 1, 1, 1, 1])
    # the top 20% holds one of three closings, the next 40% the other two
    assert capture(y, s, 0.2) == pytest.approx(1 / 3)
    assert capture(y, s, 0.4) == pytest.approx(1 / 3 + 1 / 3)
    assert capture(y, np.ones(10), 0.1) == pytest.approx(0.1)


def test_intervals_resample_whole_addresses():
    y, s = draw(1000)
    alone = intervals({"m": s}, y, np.arange(1000), auc, reps=300)["m"]
    copies = intervals({"m": np.tile(s, 4)}, np.tile(y, 4), np.tile(np.arange(1000), 4), auc, reps=300)["m"]
    assert copies[1] - copies[0] == pytest.approx(alone[1] - alone[0], rel=0.25)
    assert alone[0] < auc(y, s) < alone[1]


def test_calibration_compares_predicted_with_observed():
    rng = np.random.default_rng(2)
    p = rng.random(20000)
    t = calibration(rng.random(20000) < p, p)
    assert len(t) == 10 and (t.predicted - t.observed).abs().max() < 0.04


def test_wilson_and_poisson_against_published_values():
    # Newcombe (1998), 81 of 263 and 0 of 20
    assert wilson(81, 263) == pytest.approx((0.2553, 0.3662), abs=1e-4)
    assert wilson(0, 20) == pytest.approx((0.0, 0.1611), abs=1e-4)
    # exact Poisson limits for 10 events: 4.795 to 18.390
    assert poisson_ratio(10, 20.0) == pytest.approx((0.5, 4.795 / 20, 18.390 / 20), abs=1e-4)
    assert poisson_ratio(0, 2.0) == pytest.approx((0.0, 0.0, 3.6889 / 2), abs=1e-4)
