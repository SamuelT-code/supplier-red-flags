import re
from pathlib import Path

import pandas as pd
import pytest

import report

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="module")
def text():
    return report.results_text(report.read())


def test_text_only_uses_numbers_from_the_result_files(text):
    r = report.read()
    assert f"{r['flags'].total.iloc[0]:,}" in text
    closed, forced = (r["suppliers"][o]["groups"]["all"] for o in ("closed", "forced"))
    for n in (closed["observed"], forced["observed"], round(closed["expected"]), round(forced["expected"])):
        assert str(n) in text
    assert f"{r['test']['forced']['models']['count']['auc']:.2f}" in text


def test_the_sentence_about_forced_closings_follows_the_interval():
    g = {"observed": 39, "expected": 34.0, "ratio": 1.15, "low": 0.8, "high": 1.6}
    assert "about as often" in report.forced_sentence(g)
    assert "more often" in report.forced_sentence(g | {"low": 1.1})
    assert "less often" in report.forced_sentence(g | {"ratio": 0.5, "low": 0.3, "high": 0.8})


def test_numbers_stand_in_the_order_of_the_flags_they_belong_to(text):
    f = report.read()["flags"]
    assert f"almost no capital or no auditor were wound up only half as often as the rest " \
           f"({f.forced_adjusted_ratio['low_capital']:.2f} and {f.forced_adjusted_ratio['no_auditor']:.2f} times)" in text
    assert f"is {f.closed_adjusted_ratio['general_trading']:.2f} and {f.closed_adjusted_ratio['renamed']:.2f}" in text


def test_late_accounts_go_with_more_closings_of_both_kinds(text):
    late = report.read()["flags"].loc["overdue"]
    assert late.closed_adjusted_ratio_low > 1 and late.forced_adjusted_ratio_low > 1
    assert f"They were also wound up by a court or creditors {late.forced_adjusted_ratio:.1f} times as often." in text


def test_the_flags_named_for_suppliers_are_the_ones_with_a_clear_gap(text):
    t = pd.read_csv(ROOT / "reports/supplier_flags.csv").set_index(["outcome", "flag"])
    clear = t[(t.low_with > t.high_without) | (t.low_without > t.high_with)]
    assert set(clear.index) == {("closed", "new"), ("closed", "low_capital"), ("closed", "no_auditor")}
    for flag, words in (("overdue", "late accounts made no clear difference ({} closed, against {} of the others)"), ("new", "were new ({} against {})"),
                        ("low_capital", "had almost no capital ({} against {})"), ("no_auditor", "had no auditor ({} against {})")):
        r = t.loc[("closed", flag)]
        assert words.format(f"{r.hits_with / r.n_with:.1%}", f"{r.hits_without / r.n_without:.1%}") in text


def test_ranges_that_round_to_one_number_are_written_once():
    assert report.times(1.171, 1.188) == "about 1.2 times"
    assert report.times(1.04, 1.76) == "1.0 to 1.8 times"


def test_readme_holds_the_current_results():
    readme = (ROOT / "README.md").read_text()
    assert report.fill(readme, report.texts()) == readme, "run make report"


def test_the_data_quality_page_only_quotes_its_tables():
    page, tables = ((ROOT / f"reports/{f}.md").read_text() for f in ("data_quality", "data_quality_tables"))
    quoted = re.findall(r"\d{1,3}(?:,\d{3})+|\d+\.\d+", page)
    assert len(quoted) > 20
    assert not {n for n in quoted if n.replace(",", "") not in re.findall(r"[\d.]+", tables)}
