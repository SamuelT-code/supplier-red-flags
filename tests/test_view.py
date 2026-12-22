import pandas as pd
import pytest

from view import PROFILE, flag_view, headline, in_100, moves, stands_out


def rates(**flags):
    rows = [{"flag": k, "n_with": 200, "with": a, "low_with": a - m, "high_with": a + m, "n_without": 800, "without": b, "low_without": b - m,
             "high_without": b + m} for k, (a, b, m) in flags.items()]
    return pd.DataFrame(rows)


def test_the_headline_names_the_flag_that_is_clearly_different():
    v = rates(new=(0.05, 0.02, 0.005), one_officer=(0.12, 0.02, 0.08))
    # one officer has the larger gap, but its interval reaches down to the others
    assert stands_out(v) == "new"
    assert headline(v, "closed") == "Widest gap: new (under 3 years). 5.0% of these companies closed, against 2.0% of the others."


def test_the_headline_says_when_a_flag_points_the_other_way_or_nothing_differs():
    v = rates(secured_debt=(0.20, 0.45, 0.01), renamed=(0.40, 0.41, 0.02))
    assert headline(v, "closed") == "Widest gap: secured debt. 20% of these companies closed, against 45% of the others."
    assert headline(rates(renamed=(0.010, 0.011, 0.005)), "forced") == "No flag stands out: every difference is within the margin of error."


def test_view_reads_the_published_results():
    for group in ("all", "suppliers"):
        for outcome in ("closed", "forced"):
            v = flag_view(group, outcome)
            assert len(v) == (9 if group == "all" else 10)
            assert ((v.low_with <= v["with"]) & (v["with"] <= v.high_with)).all()
            assert v.label.str.len().max() <= 32


@pytest.mark.parametrize("chance, text", [(0.4132, "41 in 100"), (0.0083, "0.8 in 100"), (0.0321, "3.2 in 100")])
def test_chances_read_as_counts(chance, text):
    assert in_100(chance) == text


def test_moves_change_one_answer_at_a_time():
    typical = dict(PROFILE)
    profile = typical | {"days_overdue": 90, "officers": 1}
    score = lambda d: 0.1 + 0.4 * (d.days_overdue > 30).to_numpy() + 0.0 * d.officers.to_numpy()
    m = moves(profile, typical, score)
    assert m.set_index("question").points.round(6).to_dict() == {"Overdue accounts": 40.0, "Officers": 0.0}
