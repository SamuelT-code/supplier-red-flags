"""Do the red flags hold for companies that won government tenders? Run with: make suppliers"""
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from flags import flag_table, study
from metrics import intervals, measures, poisson_ratio, wilson
from model import CHOICE, GRIDS, features, fit_boosting, predict, scores_for, split

# the files of the old register run from FIRST to THEN
FIRST, THEN, NOW = date(2019, 8, 1), date(2020, 2, 8), date(2026, 11, 30)


def _number(days):
    return pd.to_datetime(pd.Series(days)).map(pd.Timestamp.toordinal).to_numpy()


def period_left(first_award, start, days=(FIRST, NOW), used=(0, 1)):
    """Share of a company's time between the two registers that comes after its first award."""
    after, whole = (1 - np.interp(_number(day), _number(days), used) for day in (first_award, start))
    return after / whole


def clock(timing, outcome):
    """The same, but time runs as fast as companies were seen to close in the files of 2021."""
    rate = -np.log(1 - timing[outcome] / timing.companies)
    # nothing was seen before THEN, so the average rate fills that gap
    return [FIRST, THEN, *timing.day], np.r_[-(THEN - FIRST) / (NOW - THEN), 0, rate / rate.iloc[-1]]


def chance_after(p, share):
    # with a constant yearly rate, the chance of surviving part of the period is the whole one to that power
    return 1 - (1 - p) ** share


def winners(companies, suppliers):
    s = suppliers[suppliers.company_id.notna()].astype({"company_id": companies.company_id.dtype})
    w = companies[companies.supplier].merge(s[["company_id", "first_award", "first_amount", "tenders"]], on="company_id", validate="1:1")
    assert len(w) == companies.supplier.sum()
    return w.assign(big_award=w.in_sgd.astype(bool) & (w.first_amount >= 10 * w.capital))


def flag_rates(f, happened):
    rows = []
    for flag in f:
        row = {"flag": flag}
        for name, group in (("with", happened[f[flag]]), ("without", happened[~f[flag]])):
            low, high = wilson(int(group.sum()), len(group))
            row |= {f"n_{name}": len(group), f"hits_{name}": int(group.sum()), f"low_{name}": low, f"high_{name}": high}
        rows.append(row)
    return pd.DataFrame(rows)


def observed_vs_expected(happened, chance):
    observed, expected = int(happened.sum()), float(chance.sum())
    ratio, low, high = poisson_ratio(observed, expected)
    return {"suppliers": len(happened), "observed": observed, "expected": expected, "ratio": ratio, "low": low, "high": high}


def compare(train, w, f, outcome, settings, timing):
    happened = w[outcome].to_numpy()
    scores = scores_for(train, w, outcome, settings)
    left = period_left(w.first_award, w.as_of)
    chance = chance_after(scores["boosting"], left)
    building = w.division.isin(["41", "42", "43"]).to_numpy()
    # not by number of tenders: a company has to survive to win again
    groups = {"all": np.ones(len(w), bool), "construction": building, "other industries": ~building, **{k: f[k].to_numpy() for k in f}}
    ranking = {k: scores[k] for k in ("count", "logistic", "boosting")}
    ranges = intervals(ranking, happened, w.address_id.to_numpy())
    other_clock = chance_after(scores["boosting"], period_left(w.first_award, w.as_of, *clock(timing, outcome)))
    # how much the expected number depends on the size of the trees
    grid = [chance_after(predict(fit_boosting(features(train), train[outcome], g), features(w)), left).sum()
            for g in GRIDS[outcome]]
    return {"groups": {k: observed_vs_expected(happened[m], chance[m]) for k, m in groups.items()},
            "timing as seen in letter A": observed_vs_expected(happened, other_clock),
            "expected with other tree sizes": [float(min(grid)), float(max(grid))],
            "ranking": {k: {m: {"value": v, "interval": ranges[k][m]} for m, v in measures(happened, s).items()} for k, s in ranking.items()}}


if __name__ == "__main__":
    companies = study(pd.read_parquet("data/companies.parquet"))
    choice = json.loads(CHOICE.read_text())
    w = winners(companies, pd.read_parquet("data/suppliers.parquet"))
    f = flag_table(w).assign(big_award=w.big_award)
    train = companies[split(companies)[0]]
    timing = pd.read_csv("reports/timing.csv")
    out = {o: compare(train, w, f, o, choice[o]["settings"], timing) for o in GRIDS}
    Path("reports/suppliers.json").write_text(json.dumps(out, indent=1) + "\n")
    rates = pd.concat({o: flag_rates(f, w[o].to_numpy()) for o in GRIDS}, names=["outcome"]).reset_index("outcome")
    rates.to_csv("reports/supplier_flags.csv", index=False, float_format="%.5f")
    for o in out:
        print(o, {k: [round(v, 3) for v in g.values()] for k, g in out[o]["groups"].items()},
              out[o]["timing as seen in letter A"], out[o]["expected with other tree sizes"])
        print({k: {m: [round(v["value"], 3), *(round(x, 3) for x in v["interval"])] for m, v in r.items()} for k, r in out[o]["ranking"].items()})
