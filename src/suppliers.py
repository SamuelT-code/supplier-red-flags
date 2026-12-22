"""Do the red flags hold for companies that won government tenders? Run with: make suppliers"""
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from flags import FLAGS, flag_table, study
from metrics import auc, intervals, poisson_ratio, wilson
from model import CHOICE, scores_for, split

THEN, NOW = date(2020, 2, 8), date(2026, 11, 30)
BIG_AWARD = "First award at least 10 times the capital"


def period_left(first_award):
    """Share of the time between the two registers that comes after the first award."""
    return (pd.Timestamp(NOW) - pd.to_datetime(first_award)).dt.days / (NOW - THEN).days


def chance_after(p, share):
    # with a constant yearly rate, the chance of surviving part of the period is the whole one to that power
    return 1 - (1 - p) ** share


def winners(companies, suppliers):
    s = suppliers[suppliers.company_id.notna()].astype({"company_id": companies.company_id.dtype})
    w = companies[companies.supplier].merge(s[["company_id", "first_award", "first_amount", "tenders"]], on="company_id", validate="1:1")
    assert len(w) == companies.supplier.sum()
    return w.assign(big_award=w.in_sgd.astype(bool) & (w.first_amount >= 10 * w.capital))


def flag_rates(f, closed):
    rows = []
    for flag in f:
        row = {"flag": flag}
        for name, group in (("with", closed[f[flag]]), ("without", closed[~f[flag]])):
            low, high = wilson(int(group.sum()), len(group))
            row |= {f"n_{name}": len(group), f"closed_{name}": int(group.sum()), f"low_{name}": low, f"high_{name}": high}
        rows.append(row)
    return pd.DataFrame(rows)


def observed_vs_expected(closed, chance):
    expected = float(chance.sum())
    ratio, low, high = poisson_ratio(int(closed.sum()), expected)
    return {"suppliers": len(closed), "observed": int(closed.sum()), "expected": expected, "ratio": ratio, "low": low, "high": high}


if __name__ == "__main__":
    companies = study(pd.read_parquet("data/companies.parquet"))
    choice = json.loads(CHOICE.read_text())
    w = winners(companies, pd.read_parquet("data/suppliers.parquet"))
    f = flag_table(w).assign(big_award=w.big_award)
    closed = w.closed.to_numpy()

    scores = scores_for(companies[split(companies)[0]], w, choice["settings"])
    chance = chance_after(scores[choice["main"]], period_left(w.first_award).to_numpy())
    groups = {"all": np.ones(len(w), bool), "won one tender": (w.tenders == 1).to_numpy(), "won several": (w.tenders > 1).to_numpy(),
              **{k: f[k].to_numpy() for k in f}}
    ranking = {k: scores[k] for k in ("count", "logistic", "boosting")}
    ranges = intervals(ranking, closed, w.company_id.to_numpy(), auc)
    out = {"forced": int(w.forced.sum()), "groups": {k: observed_vs_expected(closed[m], chance[m]) for k, m in groups.items()},
           "auc": {k: {"auc": auc(closed, s), "interval": ranges[k]} for k, s in ranking.items()}}
    flag_rates(f, closed).to_csv("reports/supplier_flags.csv", index=False, float_format="%.5f")
    Path("reports/suppliers.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    print(flag_rates(f, closed).assign(label=lambda t: t.flag.map(FLAGS | {"big_award": BIG_AWARD})).round(3).to_string())
