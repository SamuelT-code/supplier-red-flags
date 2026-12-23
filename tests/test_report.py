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


def test_late_accounts_are_the_flag_for_closings_of_any_kind(text):
    ratio = report.read()["flags"].closed_adjusted_ratio
    assert ratio.idxmax() == "overdue"
    assert f"still closed {ratio['overdue']:.1f} times as often, and no other flag gets past {ratio.drop('overdue').max():.1f}" in text


def test_secured_debt_is_the_flag_for_forced_closings(text):
    f = report.read()["flags"]
    ratio = f.forced_adjusted_ratio
    assert ratio.idxmax() == "secured_debt"
    assert set(f.index[f.forced_adjusted_ratio_low > 1]) == {"secured_debt", "overdue", "renamed", "new"}
    assert f"Secured debt matters most: with everything else held equal, such companies were wound up {ratio['secured_debt']:.1f} times as often" in text
    assert f"Overdue accounts ({ratio['overdue']:.1f} times), an earlier name ({ratio['renamed']:.1f}) and being new ({ratio['new']:.1f})" in text
    assert f"almost no capital ({ratio['low_capital']:.2f}) or no auditor ({ratio['no_auditor']:.2f})" in text


def test_the_flags_named_for_suppliers_are_the_ones_with_a_clear_gap(text):
    t = pd.read_csv(ROOT / "reports/supplier_flags.csv").set_index(["outcome", "flag"])
    clear = t[(t.low_with > t.high_without) | (t.low_without > t.high_with)]
    assert set(clear.index) == {("closed", "new"), ("closed", "low_capital"), ("closed", "no_auditor"), ("closed", "one_officer")}
    for flag, words in (("new", "were new ({} against {})"), ("low_capital", "had almost no capital ({} against {})"),
                        ("no_auditor", "had no auditor ({} against {})")):
        r = t.loc[("closed", flag)]
        assert words.format(f"{r.hits_with / r.n_with:.1%}", f"{r.hits_without / r.n_without:.1%}") in text
    assert f"only {int(t.loc[('closed', 'one_officer')].n_with)} suppliers had that" in text


def test_a_missing_auditor_is_the_one_supplier_flag_for_forced_closings(text):
    g = report.read()["suppliers"]["forced"]["groups"]
    assert [k for k, v in g.items() if v["low"] > 1 or v["high"] < 1] == ["no_auditor"]
    assert f"{g['no_auditor']['observed']} suppliers without an auditor were wound up, where {g['no_auditor']['expected']:.0f} were expected" in text


def test_the_column_that_gives_the_outcome_away_is_named_with_its_score(text):
    m = report.read()["test"]["closed"]["models"]
    assert m["due date only"]["auc"] > m["one download"]["auc"] - 0.01
    assert f"only the due date taken from 2026, the AUC is already {m['due date only']['auc']:.2f}" in text


def test_readme_holds_the_current_results():
    readme = (ROOT / "README.md").read_text()
    assert report.fill(readme, report.texts()) == readme, "run make report"


def test_the_data_quality_page_only_quotes_its_tables():
    page, tables = ((ROOT / f"reports/{f}.md").read_text() for f in ("data_quality", "data_quality_tables"))
    quoted = re.findall(r"\d{1,3}(?:,\d{3})+|\d+\.\d+", page)
    assert len(quoted) > 20
    assert not {n for n in quoted if n.replace(",", "") not in re.findall(r"[\d.]+", tables)}
