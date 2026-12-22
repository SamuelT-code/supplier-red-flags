import pandas as pd

import build as builder


def test_exported_companies_cannot_be_looked_up_by_name(build, tmp_path):
    then = [{"uen": "201012345K", "entity_name": "ALPHA PTE. LTD.", "postal_code": "048616", "level_no": "10", "unit_no": "01"},
            {"uen": "201154321Z", "entity_name": "BETA PTE. LTD."}]
    con = build(then, then, [{"tender_no": "T1", "supplier_name": "BETA PTE LTD"}])
    builder.export(con, tmp_path)
    companies = pd.read_parquet(tmp_path / "companies.parquet")
    assert len(companies) == 2
    text = companies.to_csv()
    assert not any(secret in text for secret in ("201012345K", "ALPHA", "048616", "BETA"))


def test_exported_suppliers_point_to_their_2020_row(build, tmp_path):
    then = [{"uen": "1", "entity_name": "BETA PTE. LTD.", "no_of_officers": "7"}]
    now = then + [{"uen": "2", "entity_name": "YOUNG PTE. LTD.", "registration_incorporation_date": "2021-01-01"},
                  {"uen": "3", "entity_name": "TAN AH KOW TRADING", "entity_type_description": "Sole Proprietorship/ Partnership"}]
    con = build(then, now, [{"tender_no": f"T{i}", "supplier_name": n} for i, n in
                            enumerate(["BETA PTE LTD", "YOUNG PTE LTD", "TAN AH KOW TRADING"])])
    builder.export(con, tmp_path)
    s, c = (pd.read_parquet(tmp_path / f"{f}.parquet") for f in ("suppliers", "companies"))
    # sole proprietors are people, so their names stay out
    assert list(s.name) == ["BETA PTE. LTD.", "YOUNG PTE. LTD."]
    assert c.set_index("company_id").officers[s.company_id.iloc[0]] == 7
    assert pd.isna(s.company_id.iloc[1])


def test_export_is_the_same_every_time(build, tmp_path):
    then = [{"uen": str(i), "entity_name": f"C{i} PTE. LTD."} for i in range(50)]
    con = build(then, then)
    builder.export(con, tmp_path)
    first = (tmp_path / "companies.parquet").read_bytes()
    builder.export(con, tmp_path)
    assert (tmp_path / "companies.parquet").read_bytes() == first
    assert pd.read_parquet(tmp_path / "companies.parquet").company_id.is_unique
