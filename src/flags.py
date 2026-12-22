"""The nine red flags and how often companies with and without them closed. Run with: make flags"""
import numpy as np
import pandas as pd

from effects import compare

FLAGS = {
    "new": "Less than 3 years old",
    "low_capital": "Paid-up capital of 1,000 or less",
    "overdue": "Accounts more than 30 days overdue",
    "one_officer": "Fewer than two officers",
    "secured_debt": "Secured debt",
    "no_auditor": "No auditor",
    "shared_address": "50 or more companies at the same unit",
    "general_trading": "General wholesale trade",
    "renamed": "Changed its name before",
}
AGE_BANDS = [1, 2, 3, 5, 10, 20]
# last division of each section in the industry classification (SSIC)
SECTIONS = {3: "A", 9: "B", 33: "C", 35: "D", 39: "E", 43: "F", 47: "G", 53: "H", 56: "I", 63: "J", 66: "K", 68: "L", 75: "M",
            82: "N", 84: "O", 85: "P", 88: "Q", 93: "R", 96: "S", 98: "T", 99: "U"}


def section(division):
    return next(letter for last, letter in SECTIONS.items() if int(division) <= last)


def flag_table(d):
    return pd.DataFrame({
        "new": d.age < 3,
        "low_capital": d.capital <= 1000,
        "overdue": d.days_overdue > 30,
        "one_officer": d.officers < 2,
        "secured_debt": d.charges > 0,
        "no_auditor": d.auditor == "none",
        "shared_address": d.at_address >= 50,
        "general_trading": d.general_trading.astype(bool),
        "renamed": d.former_names > 0,
    })[list(FLAGS)]


def study(d):
    d = d[~d.explored & d.closed.notna()]
    return d.assign(closed=d.closed.astype(bool), forced=d.forced.astype(bool)).reset_index(drop=True)


def table(d):
    f = flag_table(d)
    industry = d.division.map({x: section(x) for x in d.division.unique()})
    # three industries have only 20 companies between them, too few to estimate, so they join the largest one
    industry = pd.get_dummies(industry.where(industry.map(industry.value_counts()) >= 100, industry.mode()[0]), drop_first=True)
    age = pd.get_dummies(np.digitize(d.age, AGE_BANDS), drop_first=True)
    out = []
    for flag in FLAGS:
        # being new is itself an age band, so it is not held equal for age
        others = [f.drop(columns=flag), industry] if flag == "new" else [f.drop(columns=[flag, "new"]), industry, age]
        row = {"flag": flag, "companies": int(f[flag].sum()), "total": len(d)}
        for outcome in ("closed", "forced"):
            for kind, covariates in (("", None), ("adjusted_", pd.concat(others, axis=1).to_numpy(float))):
                r = compare(f[flag].to_numpy(), d[outcome].to_numpy(), d.address_id.to_numpy(), covariates)
                row |= {f"{outcome}_{kind}{k}": v for k, v in r.items()}
        out.append(row)
    return pd.DataFrame(out)


if __name__ == "__main__":
    companies = study(pd.read_parquet("data/companies.parquet"))
    t = table(companies)
    t.to_csv("reports/flags.csv", index=False, float_format="%.5f")
    print(f"{len(companies):,} companies, {companies.closed.mean():.1%} closed, {companies.forced.mean():.2%} forced")
    print(t.set_index("flag")[["companies", "closed_with", "closed_without", "closed_adjusted_ratio", "forced_with", "forced_without"]].round(3))
