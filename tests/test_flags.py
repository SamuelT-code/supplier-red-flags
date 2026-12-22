import numpy as np
import pandas as pd
import pytest

from flags import FLAGS, flag_table, section, study, table

QUIET = {"age": 10.0, "capital": 50000.0, "days_overdue": -100, "officers": 3, "charges": 0, "auditor": "other", "at_address": 1,
         "general_trading": False, "former_names": 0, "division": "62", "explored": False, "supplier": False, "closed": False, "forced": False,
         "address_id": 1}


@pytest.mark.parametrize("flag, below, above", [
    ("new", {"age": 3.0}, {"age": 2.99}),
    ("low_capital", {"capital": 1000.01}, {"capital": 1000.0}),
    ("overdue", {"days_overdue": 30}, {"days_overdue": 31}),
    ("one_officer", {"officers": 2}, {"officers": 1}),
    ("secured_debt", {"charges": 0}, {"charges": 1}),
    ("no_auditor", {"auditor": "Big 4"}, {"auditor": "none"}),
    ("shared_address", {"at_address": 49}, {"at_address": 50}),
    ("general_trading", {"general_trading": False}, {"general_trading": True}),
    ("renamed", {"former_names": 0}, {"former_names": 1}),
])
def test_thresholds_are_the_ones_in_the_plan(flag, below, above):
    got = flag_table(pd.DataFrame([QUIET | below, QUIET | above]))
    assert list(got.columns) == list(FLAGS)
    assert got[flag].tolist() == [False, True]
    assert got.drop(columns=flag).to_numpy().sum() == 0


def test_a_company_without_share_capital_is_not_low_on_capital():
    assert not flag_table(pd.DataFrame([QUIET | {"capital": np.nan}])).low_capital[0]


def test_study_leaves_out_letter_a_and_merged_companies():
    d = pd.DataFrame([QUIET, QUIET | {"explored": True}, QUIET | {"closed": None}])
    assert len(study(d)) == 1 and study(d).closed.dtype == bool


def test_sections_follow_the_industry_classification():
    assert [section(x) for x in ("01", "46", "47", "62", "64", "70", "99")] == ["A", "G", "G", "J", "K", "M", "U"]


def test_table_has_observed_and_adjusted_shares_for_both_outcomes():
    rng = np.random.default_rng(3)
    n = 3000
    d = pd.DataFrame([QUIET] * n).assign(
        age=rng.uniform(0, 30, n), capital=rng.choice([1.0, 50000.0], n), days_overdue=rng.choice([-10, 90], n), officers=rng.choice([1, 3], n),
        charges=rng.choice([0, 2], n), auditor=rng.choice(["none", "other"], n), at_address=rng.choice([1, 80], n),
        general_trading=rng.random(n) < 0.3, former_names=rng.choice([0, 1], n), division=rng.choice(["46", "62"], n), address_id=range(n))
    d["closed"] = rng.random(n) < np.where(d.days_overdue > 30, 0.6, 0.2)
    d["forced"] = d.closed & (rng.random(n) < 0.3)
    # a handful of companies in an industry of their own must not break the regression
    d.loc[:2, ["division", "closed", "forced"]] = ["97", False, False]
    t = table(d).set_index("flag")
    assert list(t.index) == list(FLAGS)
    assert t.companies["overdue"] == (d.days_overdue > 30).sum()
    assert t.closed_adjusted_difference["overdue"] == pytest.approx(0.4, abs=0.05)
    assert t.closed_adjusted_difference_low["renamed"] < 0 < t.closed_adjusted_difference_high["renamed"]
    assert t.forced_with["overdue"] == pytest.approx(d.forced[d.days_overdue > 30].mean())
