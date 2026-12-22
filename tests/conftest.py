import csv
from pathlib import Path

import duckdb
import pytest

from run_sql import run

ROOT = Path(__file__).parents[1]
SHARED = ["uen", "entity_name", "entity_type_description", "company_type_description", "entity_status_description",
          "registration_incorporation_date", "account_due_date", "annual_return_date", "no_of_officers",
          "primary_ssic_code", "postal_code", "level_no", "unit_no", *(f"former_entity_name{i}" for i in range(1, 16))]
MONEY = ["no_of_charges", "name_of_audit_firm1",
         *(f"paid_up_capital{i}_{part}" for i in (1, 2) for part in ("currency", "ordinary", "preference", "others"))]
COMPANY = {"entity_type_description": "Local Company", "entity_status_description": "Live Company",
           "company_type_description": "PRIVATE COMPANY LIMITED BY SHARES", "registration_incorporation_date": "2010-05-01",
           "account_due_date": "2020-07-31", "no_of_officers": "3", "primary_ssic_code": "62021", "no_of_charges": "0",
           "paid_up_capital1_currency": "SGD", "paid_up_capital1_ordinary": "50000"}


def write(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, columns, restval="na", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


@pytest.fixture
def build(tmp_path, monkeypatch):
    """Write tiny raw files, run the real SQL on them and return the database."""
    monkeypatch.chdir(tmp_path)

    def make(then, now, awards=(), upto=3, between=()):
        for folder, columns, rows in (("2020-02", SHARED + MONEY, then), ("2026-12", SHARED, now)):
            by_file = {}
            for r in rows:
                by_file.setdefault(r.get("file", "a"), []).append(COMPANY | r)
            for letter, group in by_file.items():
                write(tmp_path / f"data/raw/{folder}/acra_{letter}.csv", columns, group)
        for day, rows in dict(between).items():
            write(tmp_path / f"data/raw/2021/acra_a_{day}.csv", SHARED + MONEY, [COMPANY | r for r in rows])
        write(tmp_path / "data/raw/gebiz.csv", ["tender_no", "agency", "award_date", "supplier_name", "awarded_amt"],
              [{"agency": "Agency", "award_date": "1/6/2022", "awarded_amt": "100000"} | a for a in awards])
        (tmp_path / "sql").mkdir(exist_ok=True)
        (tmp_path / "sql/status_groups.csv").write_text((ROOT / "sql/status_groups.csv").read_text())
        con = duckdb.connect()
        for f in sorted((ROOT / "sql").glob("0*.sql"))[:upto]:
            run(con, f.read_text())
        return con

    return make
