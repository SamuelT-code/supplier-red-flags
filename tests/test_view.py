import json
import re

import pandas as pd
import pytest

from view import (MEANING, PROFILE, ROOT, SHORT, checklist, closed_share, directions, flag_view, headline, in_100, moves, stands_out,
                  street_rows)

RESULTS = json.loads((ROOT / "reports/test_results.json").read_text())


def rates(**flags):
    rows = [{"flag": k, "n_with": 200, "with": a, "low_with": a - m, "high_with": a + m, "n_without": 800, "without": b, "low_without": b - m,
             "high_without": b + m} for k, (a, b, m) in flags.items()]
    return pd.DataFrame(rows)


def test_the_headline_names_the_flag_that_is_clearly_different():
    v = rates(new=(0.05, 0.02, 0.005), one_officer=(0.12, 0.02, 0.08))
    # one officer has the larger gap, but its interval reaches down to the others
    assert stands_out(v) == "new"
    assert headline(v, "closed") == "Clearest gap: new (under 3 years). 5.0% of these companies closed, against 2.0% of the others."


def test_the_headline_says_when_a_flag_points_the_other_way_or_nothing_differs():
    v = rates(secured_debt=(0.20, 0.45, 0.01), renamed=(0.40, 0.41, 0.02))
    assert headline(v, "closed") == "Clearest gap: secured debt. 20% of these companies closed, against 45% of the others."
    assert headline(rates(renamed=(0.010, 0.011, 0.005)), "forced") == "No flag stands out in the plain shares: every difference is within the margin of error."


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


def street_of(group, outcome):
    return street_rows(flag_view(group, outcome), outcome)


def test_streets_count_out_of_100_and_out_of_1000_when_closings_are_rare():
    common, rare = street_of("all", "closed"), street_of("all", "forced")
    assert common["rows"][0]["label"].startswith("Overdue") and [s["closed"] for s in common["rows"][0]["streets"]] == [71, 35]
    assert rare["rows"][0]["label"] == "Secured debt" and [s["closed"] for s in rare["rows"][0]["streets"]] == [18, 7]
    for view, of in ((common, 100), (rare, 1000)):
        assert {s["of"] for r in view["rows"] for s in r["streets"]} == {of}
        json.dumps(view)


def test_the_street_opens_on_the_flag_in_the_headline():
    for group in ("all", "suppliers"):
        view = street_of(group, "closed")
        assert view["rows"][view["selected"]]["label"].lower() in headline(flag_view(group, "closed"), "closed").lower()
    assert street_of("suppliers", "forced")["selected"] == 0


def test_a_ratio_whose_interval_holds_one_reads_as_about_as_often():
    notes = {r["label"]: r["note"] for r in street_of("all", "closed")["rows"]}
    assert "closed about as often" in notes["Renamed before"]
    assert "closed 1.95 times as often" in notes["Overdue accounts (30+ days)"]


def test_supplier_flags_come_with_their_counts_and_interval():
    view = street_of("suppliers", "closed")
    row = next(r for r in view["rows"] if r["label"] == "One officer")
    assert row["note"].startswith("3 of 42 suppliers with the flag closed.") and "2.5% to 19%" in row["note"]
    assert all(r["high"] <= view["top"] for r in view["rows"])


def test_every_flag_says_what_it_means():
    for group in ("all", "suppliers"):
        rows = street_of(group, "closed")["rows"]
        assert all(r["meaning"].endswith(".") for r in rows)
    assert set(MEANING) == set(SHORT)


def test_the_checklist_is_compared_with_chance_and_the_model():
    c = checklist(RESULTS)
    assert [(s["key"], s["found"]) for s in c] == [("count", 5), ("chance", 10), ("boosting", 40)]
    assert c[0]["interval"] == "3 to 7" and c[1]["interval"] is None


def test_flags_are_grouped_by_the_way_they_point():
    r = directions(flag_view("all", "forced")).set_index("flag").points
    assert set(r.index[r == "More often"]) == {"new", "overdue", "secured_debt", "renamed"}
    assert set(r.index[r == "Less often"]) == {"low_capital", "one_officer", "no_auditor", "general_trading"}
    assert r["shared_address"] == "No clear difference"


def test_the_picture_has_as_many_dark_shops_as_the_results():
    drawn = (ROOT / "art/night.py").read_text()
    shut, all_shops = (len(re.search(rf"^{name} = \((.*?)\)", drawn, re.M).group(1).split(",")) for name in ("SHUT", "FRONTS"))
    assert all_shops == 10 and shut == round(10 * flag_view("all", "closed").pipe(closed_share))
