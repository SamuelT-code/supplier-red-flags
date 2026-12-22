import duckdb

import run_sql


def test_run_returns_tables_with_their_titles():
    out = run_sql.run(duckdb.connect(), "-- Q1. one\nSELECT 1 AS a;\nCREATE TABLE t (x INT);\n-- Q2. two\nSELECT 2 AS b;")
    assert "Q1. one" in out and "Q2. two" in out and out.index("Q1") < out.index("Q2")
