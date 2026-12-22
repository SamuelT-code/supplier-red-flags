"""Turn the raw registers and awards into the two small tables the analysis needs. Run with: make build"""
import json
from pathlib import Path

import duckdb

from run_sql import run

STEPS = ["sql/01_registers.sql", "sql/02_links.sql", "sql/03_companies.sql", "sql/04_timing.sql"]


def export(con, folder):
    # the id is a shuffled number, so the file has no names, UENs or addresses
    con.execute("CREATE OR REPLACE TABLE ids AS SELECT uen, row_number() OVER (ORDER BY md5(uen)) AS company_id FROM companies")
    con.execute(f"""COPY (SELECT company_id, c.* EXCLUDE (uen) FROM companies c JOIN ids USING (uen) ORDER BY company_id)
                    TO '{folder}/companies.parquet' (COMPRESSION zstd)""")
    # sole proprietors and partnerships often carry a person's name, so only companies are kept
    con.execute(f"""COPY (
        SELECT n.name, uen, n.registered, n.status, g.outcome, s.* EXCLUDE (uen), company_id
        FROM suppliers s JOIN reg26 n USING (uen) JOIN status_groups g ON g.status = n.status LEFT JOIN ids USING (uen)
        WHERE n.entity_type = 'Local Company' ORDER BY n.name, uen)
        TO '{folder}/suppliers.parquet' (COMPRESSION zstd)""")


if __name__ == "__main__":
    Path("data/register.duckdb").unlink(missing_ok=True)
    with duckdb.connect("data/register.duckdb") as con:
        for step in STEPS:
            run(con, Path(step).read_text())
        unknown = con.execute("SELECT DISTINCT status FROM reg26 WHERE entity_type = 'Local Company' EXCEPT SELECT status FROM status_groups").fetchall()
        assert not unknown, f"add these to sql/status_groups.csv: {unknown}"
        export(con, "data")
        con.execute("COPY timing TO 'reports/timing.csv' (HEADER)")
        Path("reports/data_quality_tables.md").write_text(run(con, Path("sql/05_checks.sql").read_text()) + "\n")
        facts = con.execute(Path("sql/06_facts.sql").read_text()).df().to_dict("records")[0]
        Path("reports/facts.json").write_text(json.dumps(facts, indent=1) + "\n")
        for t in ("companies", "suppliers"):
            print(t, con.execute(f"SELECT count(*) FROM 'data/{t}.parquet'").fetchone()[0], "rows")
