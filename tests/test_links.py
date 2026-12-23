def rows(con, sql):
    return con.execute(sql).fetchall()


def test_links_by_current_and_former_name_but_not_by_similarity(build):
    now = [{"uen": "1", "entity_name": "AECOM SINGAPORE PTE. LTD."},
           {"uen": "2", "entity_name": "NEW NAME PTE. LTD.", "former_entity_name2": "OLD NAME PTE LTD"}]
    con = build(now, now, [{"tender_no": "T1", "supplier_name": "Aecom Singapore Pte Ltd"},
                           {"tender_no": "T2", "supplier_name": "OLD NAME PTE. LTD."},
                           {"tender_no": "T3", "supplier_name": "SECOM SINGAPORE PTE. LTD."}], upto=2)
    assert rows(con, "SELECT supplier_name, uen, is_current FROM links ORDER BY uen") == [
        ("Aecom Singapore Pte Ltd", "1", True), ("OLD NAME PTE. LTD.", "2", False)]


def test_a_reused_name_goes_to_the_company_that_existed_at_the_award(build):
    now = [{"uen": "old", "entity_name": "RENAMED PTE. LTD.", "former_entity_name1": "SAME PTE. LTD.", "registration_incorporation_date": "2005-01-01"},
           {"uen": "new", "entity_name": "SAME PTE. LTD.", "registration_incorporation_date": "2024-01-01"}]
    con = build(now, now, [{"tender_no": "T1", "supplier_name": "SAME PTE. LTD.", "award_date": "1/6/2022"}], upto=2)
    assert rows(con, "SELECT uen, candidates FROM links") == [("old", 2)]


def test_of_two_older_companies_the_one_that_still_has_the_name_wins(build):
    now = [{"uen": "was", "entity_name": "RENAMED PTE. LTD.", "former_entity_name1": "SAME PTE. LTD.", "registration_incorporation_date": "2015-01-01"},
           {"uen": "is", "entity_name": "SAME PTE. LTD.", "registration_incorporation_date": "2006-01-01"}]
    con = build(now, now, [{"tender_no": "T1", "supplier_name": "SAME PTE. LTD."}], upto=2)
    assert rows(con, "SELECT uen FROM links") == [("is",)]


def test_one_row_per_company_across_spellings_and_award_lines(build):
    now = [{"uen": "1", "entity_name": "NEW PTE. LTD.", "former_entity_name1": "OLD PTE. LTD."}]
    con = build(now, now, [
        {"tender_no": "T1", "supplier_name": "OLD PTE LTD", "award_date": "2/1/2022", "awarded_amt": "10"},
        {"tender_no": "T1", "supplier_name": "OLD PTE LTD", "award_date": "2/1/2022", "awarded_amt": "5"},
        {"tender_no": "T2", "supplier_name": "NEW PTE. LTD.", "award_date": "1/2/2023", "awarded_amt": "100", "agency": "Other"},
        {"tender_no": "T3", "supplier_name": "Unknown"}], upto=2)
    assert rows(con, "SELECT uen, first_award::VARCHAR, last_award::VARCHAR, tenders, agencies, awarded, first_amount FROM suppliers") == [
        ("1", "2022-01-02", "2023-02-01", 2, 2, 115.0, 15.0)]


def test_former_names_in_2026_have_lost_their_legal_form(build):
    now = [{"uen": "private", "entity_name": "WPP PRODUCTION PTE. LIMITED", "former_entity_name1": "HOGARTH WORLDWIDE"},
           {"uen": "public", "entity_name": "METLIFE SINGAPORE LIMITED", "former_entity_name1": "PINEBRIDGE SINGAPORE"},
           {"uen": "shop", "entity_name": "NEW SHOP", "former_entity_name1": "OLD SHOP", "entity_type_description": "Sole Proprietorship/ Partnership"}]
    con = build(now, now, [{"tender_no": "T1", "supplier_name": "HOGARTH WORLDWIDE PTE. LIMITED"},
                           {"tender_no": "T2", "supplier_name": "PINEBRIDGE SINGAPORE LIMITED"},
                           {"tender_no": "T3", "supplier_name": "OLD SHOP"},
                           {"tender_no": "T4", "supplier_name": "OLD SHOP PTE. LTD."}], upto=2)
    assert rows(con, "SELECT supplier_name, uen FROM links ORDER BY 1") == [
        ("HOGARTH WORLDWIDE PTE. LIMITED", "private"), ("OLD SHOP", "shop"), ("PINEBRIDGE SINGAPORE LIMITED", "public")]


def test_a_company_that_had_closed_before_cannot_win(build):
    then = [{"uen": "dead", "entity_name": "SAME (PTE.) LIMITED", "registration_incorporation_date": "2011-01-01",
             "entity_status_description": "Dissolved - Compulsory Winding Up (Insolvency)"},
            {"uen": "live", "entity_name": "SAME PTE. LTD.", "registration_incorporation_date": "1999-01-01"}]
    con = build(then, then, [{"tender_no": "T1", "supplier_name": "SAME PTE LTD"}], upto=2)
    assert rows(con, "SELECT uen FROM links") == [("live",)]


def test_of_two_live_companies_the_one_spelled_the_same_wins(build):
    then = [{"uen": "plain", "entity_name": "CLIX PTE. LTD.", "registration_incorporation_date": "2016-01-01"},
            {"uen": "plus", "entity_name": "CLIX+ PTE. LTD.", "registration_incorporation_date": "2015-01-01"}]
    con = build(then, then, [{"tender_no": "T1", "supplier_name": "CLIX+ PTE. LTD."}], upto=2)
    assert rows(con, "SELECT uen, candidates FROM links") == [("plus", 2)]


def test_what_became_of_a_company_later_does_not_decide_the_link(build):
    then = [{"uen": "first", "entity_name": "SAME PTE. LTD.", "registration_incorporation_date": "2001-01-01"},
            {"uen": "second", "entity_name": "SAME PTE. LTD.", "registration_incorporation_date": "2015-01-01"}]
    now = [then[0], then[1] | {"entity_status_description": "Struck Off"}]
    con = build(then, now, [{"tender_no": "T1", "supplier_name": "SAME PTE. LTD."}], upto=2)
    assert rows(con, "SELECT uen FROM links") == [("second",)]
