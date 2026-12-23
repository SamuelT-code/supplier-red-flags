import pytest

SAME = [
    ("QUIN RIGHT ENTERPRISES (PTE) LTD", "Quin Right Enterprises Pte. Ltd."),
    ("FLEISHMAN-HILLARD PTE.LTD.", "FLEISHMAN HILLARD PRIVATE LIMITED"),
    ("Q'SON KITCHEN EQUIPMENT PTE LTD", "QSON KITCHEN EQUIPMENT PTE. LTD."),
    ("VICTOR ENGINEERING & TRADING PTE LTD", "VICTOR ENGINEERING AND TRADING PTE. LTD."),
    ("GREAT EASTERN GENERAL INSURANCE LIMITED", "GREAT EASTERN GENERAL INSURANCE LTD."),
    ("ACME LIMITED LIABILITY PARTNERSHIP", "ACME LLP"),
]
DIFFERENT = [
    ("AECOM SINGAPORE PTE. LTD.", "SECOM SINGAPORE PTE. LTD."),
    ("YORK HOTEL (PRIVATE) LIMITED", "YORK HOTEL"),
    ("VIERING JENTSCHURA & PARTNER LLP", "VIERING JENTSCHURA & PARTNER PTE. LTD."),
    ("ACME LTD", "ACME PTE LTD"),
]


def keys(con, a, b):
    return con.execute("SELECT name_key(?), name_key(?)", [a, b]).fetchone()


def test_spelling_of_the_legal_form_does_not_matter(build):
    con = build([{"uen": "1", "entity_name": "X"}], [{"uen": "1", "entity_name": "X"}], upto=1)
    for a, b in SAME:
        assert len(set(keys(con, a, b))) == 1, (a, b)


def test_other_companies_and_other_legal_forms_stay_apart(build):
    con = build([{"uen": "1", "entity_name": "X"}], [{"uen": "1", "entity_name": "X"}], upto=1)
    for a, b in DIFFERENT:
        assert len(set(keys(con, a, b))) == 2, (a, b)


def test_a_renamed_company_keeps_only_its_newest_row(build):
    con = build(
        [{"uen": "1", "file": "h", "entity_name": "HALYARD PTE. LTD.", "account_due_date": "2019-10-29"},
         {"uen": "1", "file": "a", "entity_name": "AVANOS PTE. LTD.", "former_entity_name1": "HALYARD PTE. LTD."}],
        [{"uen": "1", "entity_name": "AVANOS PTE. LTD."}], upto=1)
    assert con.execute("SELECT name, former_names FROM reg20").fetchall() == [("AVANOS PTE. LTD.", ["HALYARD PTE. LTD."])]


@pytest.mark.parametrize("files", [("b", "c"), ("c", "b")])
def test_a_tie_between_two_rows_does_not_depend_on_the_order_of_the_files(build, files):
    rows = [{"uen": "1", "file": files[0], "entity_name": "SECOND PTE. LTD."}, {"uen": "1", "file": files[1], "entity_name": "FIRST PTE. LTD."}]
    con = build(rows, [{"uen": "1", "entity_name": "X"}], upto=1)
    assert con.execute("SELECT name FROM reg20").fetchall() == [("FIRST PTE. LTD.",)]


def test_every_former_name_is_kept(build):
    names = {"former_entity_name1": "FIRST PTE LTD", "former_entity_name2": "SECOND PTE LTD", "former_entity_name15": "LAST PTE LTD"}
    con = build([{"uen": "1", "entity_name": "X"} | names], [{"uen": "1", "entity_name": "X"} | names], upto=1)
    for table in ("reg20", "reg26"):
        assert con.execute(f"SELECT former_names FROM {table}").fetchone()[0] == ["FIRST PTE LTD", "SECOND PTE LTD", "LAST PTE LTD"]
        assert not [c for c, *_ in con.execute(f"DESCRIBE {table}").fetchall() if c.startswith("former_names_")]


def test_na_is_an_empty_cell(build):
    con = build([{"uen": "1", "entity_name": "X", "account_due_date": "na", "postal_code": "na"}],
                [{"uen": "1", "entity_name": "X"}], upto=1)
    assert con.execute("SELECT accounts_due, postal_code FROM reg20").fetchone() == (None, None)


@pytest.mark.parametrize("row, capital", [
    ({"paid_up_capital1_ordinary": "2"}, 2),
    ({"paid_up_capital1_ordinary": "0", "paid_up_capital1_preference": "5000"}, 5000),
    ({"paid_up_capital1_ordinary": "0", "paid_up_capital2_currency": "USD", "paid_up_capital2_ordinary": "700"}, 700),
    ({"paid_up_capital1_ordinary": "na"}, None),
])
def test_capital_adds_share_classes_and_falls_back_to_the_second_currency(build, row, capital):
    con = build([{"uen": "1", "entity_name": "X"} | row], [{"uen": "1", "entity_name": "X"}], upto=1)
    assert con.execute("SELECT capital FROM reg20").fetchone()[0] == capital


def test_the_currency_belongs_to_the_capital_that_was_kept(build):
    then = [{"uen": "1", "entity_name": "MOSTLY FOREIGN PTE. LTD.", "paid_up_capital1_ordinary": "1", "paid_up_capital2_currency": "USD", "paid_up_capital2_ordinary": "500000"},
            {"uen": "2", "entity_name": "MOSTLY LOCAL PTE. LTD.", "paid_up_capital2_currency": "USD", "paid_up_capital2_ordinary": "10"}]
    con = build(then, then, upto=1)
    assert con.execute("SELECT capital, currency FROM reg20 ORDER BY uen").fetchall() == [(500000.0, "USD"), (50000.0, "SGD")]
