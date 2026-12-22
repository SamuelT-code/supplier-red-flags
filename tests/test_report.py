from pathlib import Path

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


def test_ranges_that_round_to_one_number_are_written_once():
    assert report.times(1.171, 1.188) == "about 1.2 times"
    assert report.times(1.04, 1.76) == "1.0 to 1.8 times"


def test_readme_holds_the_current_results():
    readme = (ROOT / "README.md").read_text()
    assert report.fill(readme, report.texts()) == readme, "run make report"
