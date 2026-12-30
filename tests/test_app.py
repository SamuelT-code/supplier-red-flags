import pytest
from streamlit.testing.v1 import AppTest


def open_page(name=None):
    at = AppTest.from_file("../app.py", default_timeout=60).run()
    return at.switch_page(f"app_pages/{name}.py").run() if name else at


def text(at):
    return " ".join(e.value for kind in ("title", "subheader", "markdown", "caption") for e in getattr(at, kind))


@pytest.mark.parametrize("page, title", [(None, "Which red flags are worth checking?"), ("profile", "How risky is this profile?"),
                                         ("suppliers", "What happened to government suppliers?"),
                                         ("checklist", "Do red flag checklists work?")])
def test_every_page_opens(page, title):
    at = open_page(page)
    assert not at.exception
    assert at.title[0].value == title


def test_the_headline_follows_the_choice():
    at = open_page()
    assert "overdue accounts" in at.subheader[0].value
    at.segmented_control(key="outcome").set_value("forced").run()
    assert "secured debt" in at.subheader[0].value
    at.segmented_control(key="group").set_value("suppliers").run()
    assert not at.exception and "No flag stands out" in at.subheader[0].value


def test_a_worse_profile_gets_a_higher_chance():
    at = open_page("profile")
    before = at.metric[0].value
    at.selectbox[0].set_value(700).run()
    assert not at.exception
    assert float(at.metric[0].value.split()[0]) > float(before.split()[0])


def test_a_missing_auditor_comes_with_a_warning():
    at = open_page("profile")
    assert "without an auditor" not in text(at)
    at.selectbox[1].set_value("none").run()
    assert not at.exception and "without an auditor" in text(at)


def test_the_list_can_be_narrowed_to_forced_closings():
    at = open_page("suppliers")
    everything_closed = set(at.dataframe[0].value.uen)
    at.selectbox(key="status").set_value("forced").run()
    forced = at.dataframe[0].value
    assert not at.exception and set(forced.uen) < everything_closed
    assert not forced.status.isin(["Struck Off", "Amalgamated", "Live Company"]).any()


def test_the_list_does_not_call_a_company_closed_before_it_is():
    at = open_page("suppliers")
    assert at.dataframe[0].value.status.str.startswith(("Live", "Gazetted", "In Liquidation")).any()
    assert at.selectbox(key="status").options[:2] == ["Closed or closing", "Court, creditors or receiver"]
    assert "in liquidation, about to be struck off or run by a receiver" in text(at)


def test_search_finds_a_supplier_and_says_when_there_is_none():
    at = open_page("suppliers")
    at.selectbox(key="status").set_value("all").run()
    at.text_input(key="name").set_value("aecom").run()
    assert not at.exception and at.dataframe[0].value.name.str.contains("AECOM").all()
    at.text_input(key="name").set_value("zzzz no such company").run()
    assert "No supplier matches" in at.info[0].value


def test_the_first_page_opens_with_how_many_closed():
    assert "about 4 in 10" in text(open_page())


def test_each_page_leads_on_to_the_next():
    last = {name: open_page(name).get("page_link")[-1].proto.page for name in (None, "checklist", "profile")}
    assert last == {None: "checklist", "checklist": "profile", "profile": "suppliers"}


def test_the_checklist_page_gives_both_sides():
    at = open_page("checklist")
    shown = text(at)
    assert "finds 5 of 100" in at.subheader[0].value and "10" in at.subheader[0].value
    assert "0.96" in shown and "0.72" in shown and "0.41" in shown


def test_every_status_in_the_list_is_explained():
    import pandas as pd
    from view import STATUS
    listed = pd.read_parquet("data/suppliers.parquet").status.unique()
    assert not [s for s in listed if not any(k.lower() in s.lower() for k in STATUS)]
