from pathlib import Path

import pytest

SQL = (Path(__file__).parents[1] / "sql/06_facts.sql").read_text()


def test_facts_count_links_and_what_chance_would_give(build):
    now = [{"uen": "1", "entity_name": "OLD PTE. LTD.", "registration_incorporation_date": "2001-01-01", "no_of_officers": "8"},
           {"uen": "2", "entity_name": "GONE PTE. LTD.", "registration_incorporation_date": "2002-01-01", "entity_status_description": "Struck Off"},
           {"uen": "3", "entity_name": "LATER PTE. LTD.", "registration_incorporation_date": "2025-01-01"},
           {"uen": "4", "entity_name": "LATEST PTE. LTD.", "registration_incorporation_date": "2026-01-01"}]
    then = [now[0] | {"no_of_officers": "2"}, now[1] | {"entity_status_description": "Live Company", "no_of_officers": "4"}]
    con = build(then, now, [{"tender_no": "T1", "supplier_name": "OLD PTE LTD", "awarded_amt": "300"},
                            {"tender_no": "T2", "supplier_name": "SOMEONE ELSE", "awarded_amt": "100"}],
                between={"2021-01-15": [then[0], then[1] | {"registration_incorporation_date": "2003-03-03"}]})
    f = con.execute(SQL).df().iloc[0]
    assert (f.entities_2020, f.entities_2026, f.missing_in_2026, f.supplier_names, f.linked_names) == (2, 4, 0, 2, 1)
    assert (f.linked_lines, f.linked_value) == (0.5, 0.75)
    assert (f.in_the_official_file, f.different_there) == (2, 1)
    # two of the four companies were registered after the award of June 2022
    assert (f.single_links, f.impossible_links, f.impossible_by_chance) == (1, 0, 0.5)
    assert f.officers_over_10_years_2020 == pytest.approx(3) and f.officers_over_10_years_2026 == pytest.approx(8)
    assert f.struck_off_share == 1


def test_facts_say_what_a_looser_name_rule_would_add(build):
    now = [{"uen": "1", "entity_name": "ALPHA PTE. LTD."}, {"uen": "2", "entity_name": "BETA & CO PTE. LTD."}]
    con = build(now, now, [{"tender_no": "T1", "supplier_name": "ALPHA PTE LTD", "awarded_amt": "90"},
                           {"tender_no": "T2", "supplier_name": "Beta and Co., Inc.", "awarded_amt": "9"},
                           {"tender_no": "T3", "supplier_name": "SOMEONE ELSE", "awarded_amt": "1"}], between={"2021-01-15": now})
    f = con.execute(SQL).df().iloc[0]
    assert (f.linked_names, f.looser_names, f.looser_value) == (1, 1, 0.09)
