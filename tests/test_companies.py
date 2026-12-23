import pytest


def col(con, name, order="uen"):
    return [r[0] for r in con.execute(f"SELECT {name} FROM companies ORDER BY {order}").fetchall()]


def test_only_companies_live_in_2020_that_are_in_both_registers(build):
    then = [{"uen": "1", "entity_name": "KEPT PTE. LTD."},
            {"uen": "2", "entity_name": "SHOP", "entity_type_description": "Business", "entity_status_description": "Live"},
            {"uen": "3", "entity_name": "GONE BEFORE PTE. LTD.", "entity_status_description": "Struck Off"},
            {"uen": "4", "entity_name": "NOT IN 2026 PTE. LTD."}]
    con = build(then, then[:3] + [{"uen": "5", "entity_name": "NEW PTE. LTD."}])
    assert col(con, "uen") == ["1"]


@pytest.mark.parametrize("status, outcome", [
    ("Live Company", "live"), ("Struck Off", "closed"), ("Gazetted To Be Struck Off", "closed"),
    ("In Liquidation - Compulsory Winding Up (Insolvency)", "forced"), ("Struck Off (Early Dissolution)", "forced"), ("Under Judicial Management", "forced")])
def test_outcome_comes_from_the_2026_status(build, status, outcome):
    c = {"uen": "1", "entity_name": "X PTE. LTD."}
    con = build([c], [c | {"entity_status_description": status}])
    assert con.execute("SELECT outcome, closed, forced FROM companies").fetchone() == (
        outcome, outcome != "live", outcome == "forced")


def test_merged_companies_are_left_out(build):
    c = {"uen": "1", "entity_name": "X PTE. LTD."}
    con = build([c], [c | {"entity_status_description": "Amalgamated"}])
    assert con.execute("SELECT outcome, closed FROM companies").fetchone() == ("left out", None)


def test_values_are_measured_on_the_day_of_the_old_register(build):
    c = {"uen": "1", "entity_name": "X PTE. LTD.", "registration_incorporation_date": "2018-02-08", "account_due_date": "2020-01-09",
         "name_of_audit_firm1": "ERNST & YOUNG LLP", "former_entity_name1": "Y", "former_entity_name2": "Z", "primary_ssic_code": "46900"}
    latest = {"uen": "2", "entity_name": "Y PTE. LTD.", "registration_incorporation_date": "2020-02-08"}
    con = build([c, latest], [c | {"account_due_date": "2026-12-30", "no_of_officers": "1"}, latest])
    assert con.execute("""SELECT round(age, 2), days_overdue, auditor, former_names, division, general_trading, officers,
                                 officers_now, days_overdue_now FROM companies WHERE uen = '1'""").fetchone() == (
        2.0, 30, "Big 4", 2, "46", True, 3, 1, -30)


def test_each_old_file_is_measured_on_its_own_date(build):
    late = {"entity_name": "LATE PTE. LTD.", "registration_incorporation_date": "2017-08-01", "account_due_date": "2019-09-30"}
    then = [{"uen": "1", "file": "b"} | late, {"uen": "2", "file": "b", "entity_name": "LAST PTE. LTD.", "registration_incorporation_date": "2019-08-01"},
            {"uen": "3", "file": "c"} | late, {"uen": "4", "file": "c", "entity_name": "LAST TOO PTE. LTD.", "registration_incorporation_date": "2020-02-08"}]
    con = build(then, then)
    assert con.execute("SELECT as_of::VARCHAR, round(age, 1), days_overdue FROM companies WHERE uen IN ('1', '3') ORDER BY uen").fetchall() == [
        ("2019-08-01", 2.0, -60), ("2020-02-08", 2.5, 131)]


@pytest.mark.parametrize("name, group", [("na", "none"), ("KPMG LLP", "Big 4"), ("PRICEWATERHOUSECOOPERS LLP", "Big 4"),
                                         ("DELOITTE & TOUCHE LLP", "Big 4"), ("RSM CHIO LIM LLP", "other")])
def test_auditor_group(build, name, group):
    c = {"uen": "1", "entity_name": "X PTE. LTD.", "name_of_audit_firm1": name}
    assert col(build([c], [c]), "auditor") == [group]


def test_only_live_companies_at_the_same_unit_count_as_sharing_an_address(build):
    unit = {"postal_code": "048616", "level_no": "10", "unit_no": "01"}
    then = [{"uen": "1", "entity_name": "A1"} | unit, {"uen": "2", "entity_name": "A2"} | unit,
            {"uen": "3", "entity_name": "CLOSED", "entity_status_description": "Struck Off"} | unit,
            {"uen": "4", "entity_name": "UPSTAIRS"} | unit | {"level_no": "11"},
            {"uen": "5", "entity_name": "HOUSE 1", "postal_code": "048616"}, {"uen": "6", "entity_name": "HOUSE 2", "postal_code": "048616"}]
    con = build(then, then)
    assert dict(con.execute("SELECT uen, at_address FROM companies").fetchall()) == {"1": 2, "2": 2, "4": 1, "5": 1, "6": 1}
    ids = dict(con.execute("SELECT uen, address_id FROM companies").fetchall())
    assert ids["1"] == ids["2"] and len(set(ids.values())) == 4


def test_companies_at_a_unit_are_counted_the_same_way_in_both_registers(build):
    unit = {"postal_code": "048616", "level_no": "10", "unit_no": "01"}
    then = [{"uen": "1", "entity_name": "B1"} | unit, {"uen": "2", "entity_name": "B2"} | unit, {"uen": "3", "entity_name": "ALONE"} | unit | {"unit_no": "02"},
            {"uen": "4", "entity_name": "HOUSE"}]
    now = [c | {"entity_status_description": "Struck Off"} if c["uen"] in "134" else c for c in then]
    # a closed company still counts itself, otherwise the number says that it closed
    assert dict(build(then, now).execute("SELECT uen, at_address_now FROM companies").fetchall()) == {"1": 2, "2": 1, "3": 1, "4": 1}


def test_marks_suppliers_and_the_companies_used_for_exploring(build):
    then = [{"uen": "1", "entity_name": "ALPHA PTE. LTD."}, {"uen": "2", "entity_name": "BETA PTE. LTD."},
            {"uen": "3", "entity_name": "GAMMA PTE. LTD."}]
    now = [then[0], then[1] | {"entity_name": "ACE PTE. LTD."}, then[2]]
    con = build(then, now, [{"tender_no": "T1", "supplier_name": "GAMMA PTE LTD"}])
    assert col(con, "explored") == [True, True, False]
    assert col(con, "supplier") == [False, False, True]


def test_the_side_of_the_split_belongs_to_the_address(build):
    then = [{"uen": str(i), "entity_name": f"C{i} PTE. LTD.", "postal_code": f"{i % 200:06d}", "level_no": "1", "unit_no": "1"} for i in range(600)]
    whole, part = ({u: (a, h) for u, a, h in build(rows, rows).execute("SELECT uen, address_id, held_out FROM companies").fetchall()}
                   for rows in (then, then[250:]))
    assert all(part[u][1] == whole[u][1] for u in part)
    sides = {}
    for a, h in whole.values():
        sides.setdefault(a, set()).add(h)
    assert all(len(s) == 1 for s in sides.values())
    assert 0.2 < sum(h for _, h in whole.values()) / 600 < 0.4
