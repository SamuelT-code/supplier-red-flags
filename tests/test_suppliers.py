from datetime import date

import numpy as np
import pandas as pd
import pytest

from suppliers import NOW, THEN, chance_after, clock, flag_rates, observed_vs_expected, period_left, winners


def test_period_left_runs_from_the_first_award_to_the_new_register():
    assert period_left(pd.Series([THEN, NOW]), pd.Series([THEN, THEN])).tolist() == [1.0, 0.0]
    middle = THEN + (NOW - THEN) / 2
    assert period_left(pd.Series([middle]), pd.Series([THEN]))[0] == pytest.approx(0.5, abs=1e-3)


def test_the_period_starts_at_the_date_of_the_company_s_own_file():
    early = date(2019, 8, 1)
    award = pd.Series([date(2022, 6, 1)])
    share = (NOW - award[0]).days / (NOW - early).days
    assert period_left(award, pd.Series([early]))[0] == pytest.approx(share)
    # what was seen in 2021 says nothing about 2019, so the average rate fills that gap
    timing = pd.DataFrame({"day": [THEN + (NOW - THEN) / 4, NOW], "companies": [100, 100], "closed": [40, 64]})
    after = np.log(0.6) / np.log(0.36) + (1 - np.log(0.6) / np.log(0.36)) * ((award[0] - timing.day[0]) / (NOW - timing.day[0]))
    before = (THEN - early) / (NOW - THEN)
    assert period_left(award, pd.Series([early]), *clock(timing, "closed"))[0] == pytest.approx((1 - after) / (1 + before), abs=1e-3)


def test_the_clock_can_follow_the_closings_that_were_seen():
    # a quarter of the companies closed in the first half and a quarter of the original in the second
    timing = pd.DataFrame({"day": [THEN + (NOW - THEN) / 2, NOW], "companies": [100, 100], "closed": [25, 50]})
    days, used = clock(timing, "closed")
    assert used[1:] == pytest.approx([0, np.log(0.75) / np.log(0.5), 1])
    late = period_left(pd.Series([timing.day[0]]), pd.Series([THEN]), days, used)
    assert late[0] == pytest.approx(1 - np.log(0.75) / np.log(0.5), abs=1e-3)
    # half of all closings came after that date, so a third of the companies still open then went on to close
    assert chance_after(np.array([0.5]), late)[0] == pytest.approx(1 / 3, abs=1e-3)


def test_a_constant_yearly_rate_shortens_the_chance():
    assert chance_after(np.array([0.36, 0.36]), np.array([1.0, 0.5])) == pytest.approx([0.36, 0.2])
    assert chance_after(np.array([0.9]), np.array([0.0])) == pytest.approx([0.0])


def test_winners_joins_the_first_award_to_what_was_known_in_2020():
    d = pd.DataFrame({"company_id": [1, 2, 3], "supplier": [True, True, False], "capital": [1000.0, 5e6, 1.0], "in_sgd": [True, True, True]})
    s = pd.DataFrame({"company_id": pd.array([1, 2, pd.NA], "Int64"), "first_award": [date(2022, 1, 1)] * 3,
                      "first_amount": [10000.0, 10000.0, 1.0], "tenders": [1, 2, 3], "status": ["Live Company"] * 3, "outcome": ["live"] * 3})
    w = winners(d, s)
    assert w.company_id.tolist() == [1, 2]
    assert w.big_award.tolist() == [True, False]


def test_a_foreign_currency_is_not_compared_with_the_award():
    d = pd.DataFrame({"company_id": [1], "supplier": [True], "capital": [1000.0], "in_sgd": [False]})
    s = pd.DataFrame({"company_id": pd.array([1], "Int64"), "first_award": [date(2022, 1, 1)], "first_amount": [1e6], "tenders": [1],
                      "status": ["Live Company"], "outcome": ["live"]})
    assert not winners(d, s).big_award[0]


def test_flag_rates_count_both_groups():
    f = pd.DataFrame({"overdue": [True, True, False, False, False]})
    r = flag_rates(f, np.array([True, False, True, False, False])).iloc[0]
    assert (r["n_with"], r.hits_with, r.n_without, r.hits_without) == (2, 1, 3, 1)
    assert r.low_with < 0.5 < r.high_with


def test_observed_vs_expected_adds_up_the_chances():
    r = observed_vs_expected(np.array([True, False, False, False]), np.array([0.5, 0.5, 0.5, 0.5]))
    assert (r["suppliers"], r["observed"], r["expected"], r["ratio"]) == (4, 1, 2.0, 0.5)
    assert r["low"] < 0.5 < r["high"]
