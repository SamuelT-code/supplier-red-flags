def test_timing_follows_the_same_companies_through_every_file(build):
    then = [{"uen": str(i), "entity_name": f"A{i} PTE. LTD."} for i in range(4)] + [{"uen": "9", "entity_name": "BETA PTE. LTD."}]
    first = [r | {"entity_status_description": s} for r, s in zip(then, ["Struck Off", "Live Company", "Live Company", "Live Company"])]
    second = [r | {"entity_status_description": s} for r, s in zip(then, ["Struck Off", "In Liquidation - Creditors' Voluntary Winding Up", "Live Company", "Live Company"])]
    now = [r | {"entity_status_description": s} for r, s in
           zip(then, ["Struck Off", "Dissolved - Creditors Voluntary Winding Up", "Struck Off", "Live Company", "Struck Off"])]
    con = build(then, now, upto=4, between={"2021-01-15": first, "2021-12-13": second})
    assert con.execute("SELECT day::VARCHAR, companies, closed, forced FROM timing ORDER BY day").fetchall() == [
        ("2021-01-15", 4, 1, 0), ("2021-12-13", 4, 2, 1), ("2026-11-30", 4, 3, 1)]
