"""Run a SQL file against a DuckDB file and print every SELECT as a Markdown table."""
import sys

import duckdb


def table(names, rows):
    lines = [names, ["---"] * len(names), *rows]
    return "\n".join("| " + " | ".join("" if v is None else str(v) for v in line) + " |" for line in lines)


def run(con, sql):
    out = []
    for chunk in sql.split(";\n"):
        lines = chunk.strip().rstrip(";").splitlines()
        body = "\n".join(line for line in lines if not line.startswith("--"))
        if not body.strip():
            continue
        cur = con.execute(body)
        if body.lstrip().upper().startswith(("SELECT", "WITH")):
            titles = [line[3:] for line in lines if line.startswith("-- ")]
            out.append("\n".join([*(f"### {t}" for t in titles), "", table([c[0] for c in cur.description], cur.fetchall())]))
    return "\n\n".join(out)


if __name__ == "__main__":
    with duckdb.connect(sys.argv[1]) as con, open(sys.argv[2]) as f:
        print(run(con, f.read()))
