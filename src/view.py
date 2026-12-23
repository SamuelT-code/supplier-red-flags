"""What the app shows, without any Streamlit in it."""
from pathlib import Path

import pandas as pd

from metrics import wilson

ROOT = Path(__file__).parents[1]
SHORT = {
    "new": "New (under 3 years)",
    "low_capital": "Low capital (1,000 or less)",
    "overdue": "Overdue accounts (30+ days)",
    "one_officer": "One officer",
    "secured_debt": "Secured debt",
    "no_auditor": "No auditor",
    "shared_address": "Shared address (50+ companies)",
    "general_trading": "General wholesaler",
    "renamed": "Renamed before",
    "big_award": "Award 10+ times the capital",
}
# the median supplier in the old register
PROFILE = {"age": 14.0, "capital": 400_000.0, "days_overdue": -183, "officers": 4, "charges": 0, "auditor": "other", "at_address": 2,
           "former_names": 0, "division": "46", "company_type": "EXEMPT PRIVATE COMPANY LIMITED BY SHARES", "in_sgd": True}
QUESTIONS = {"age": "Age", "capital": "Paid-up capital", "days_overdue": "Overdue accounts", "officers": "Officers", "charges": "Secured debt",
             "auditor": "Auditor", "at_address": "Shared address", "former_names": "Earlier names", "division": "Industry"}


def flag_view(group, outcome):
    """One row per flag: the share of companies that closed with it and without it."""
    if group == "suppliers":
        t = pd.read_csv(ROOT / "reports/supplier_flags.csv").query("outcome == @outcome").drop(columns="outcome")
        t["with"], t["without"] = t.hits_with / t.n_with, t.hits_without / t.n_without
    else:
        t = pd.read_csv(ROOT / "reports/flags.csv")
        t = t.rename(columns={"companies": "n_with", f"{outcome}_with": "with", f"{outcome}_without": "without",
                              **{f"{outcome}_adjusted_ratio{k}": f"ratio{k}" for k in ("", "_low", "_high")}})
        t["n_without"] = t.total - t.n_with
        for side in ("with", "without"):
            limits = [wilson(p * n, n) for p, n in zip(t[side], t[f"n_{side}"])]
            t[f"low_{side}"], t[f"high_{side}"] = zip(*limits)
    return t.assign(label=t.flag.map(SHORT)).reset_index(drop=True)


def stands_out(v):
    """The flag with the widest gap between the two intervals, if there is one at all."""
    gap = pd.concat([v.low_with - v.high_without, v.low_without - v.high_with], axis=1).max(axis=1)
    return v.flag[gap.idxmax()] if gap.max() > 0 else None


def percent(p):
    return f"{p:.0%}" if p >= 0.1 else f"{p:.1%}"


def headline(v, outcome):
    flag = stands_out(v)
    if flag is None:
        return "No flag stands out: every difference is within the margin of error."
    r = v.set_index("flag").loc[flag]
    verb = "closed" if outcome == "closed" else "were closed by a court or creditors"
    name = SHORT[flag][0].lower() + SHORT[flag][1:]
    return f"Widest gap: {name}. {percent(r['with'])} of these companies {verb}, against {percent(r['without'])} of the others."


def in_100(chance):
    n = 100 * chance
    return f"{n:.0f} in 100" if n >= 10 else f"{n:.1f} in 100"


def moves(profile, typical, score):
    """How many points the chance drops when one answer at a time goes back to the typical one."""
    changed = [k for k in QUESTIONS if profile[k] != typical[k]]
    rows = pd.DataFrame([profile, *({**profile, k: typical[k]} for k in changed)])
    p = score(rows)
    m = pd.DataFrame({"question": [QUESTIONS[k] for k in changed], "points": [100 * (p[0] - x) for x in p[1:]]})
    return m.sort_values("points", key=abs, ascending=False, ignore_index=True)
