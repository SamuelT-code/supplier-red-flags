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
# the definitions of docs/analysis_plan.md in plain words
MEANING = {
    "new": "Registered less than three years before.",
    "low_capital": "The owners had paid in 1,000 or less, in the company's own currency.",
    "overdue": "The accounts were due more than 30 days before and still not filed.",
    "one_officer": "Fewer than two officers on record. A company needs a director and a secretary, and a sole director cannot be both.",
    "secured_debt": "At least one registered charge, a loan secured on what the company owns.",
    "no_auditor": "No audit firm on record.",
    "shared_address": "At least 50 live companies were registered at the same unit.",
    "general_trading": "Its main activity was wholesale trade without a dominant product.",
    "renamed": "It had gone by another name before.",
    "big_award": "Its first award was worth at least ten times its paid-up capital.",
}
# the words of the register, by the part of the status they appear in
STATUS = {
    "Struck Off": "Taken off the register, the usual end for a company that no longer trades. Gazetted to be struck off means this is about to happen.",
    "Creditors Voluntary Winding Up": "The company stopped because it could not go on with its debts. A liquidator sells what is left for the creditors.",
    "Compulsory Winding Up": "A court ordered the company to be wound up, often because it could not pay its debts.",
    "Receiver": "Someone was put in charge of the company's property for a lender with a charge on it. The company can still be live.",
    "Amalgamated": "Merged into another company, which carries on.",
    "Converted To LLP": "Turned into a limited liability partnership.",
    "Live Company": "Still registered and not in any of the above.",
}
# the median supplier in the old register
PROFILE = {"age": 14.0, "capital": 400_000.0, "days_overdue": -183, "officers": 4, "charges": 0, "auditor": "other", "at_address": 2,
           "former_names": 0, "division": "46", "company_type": "EXEMPT PRIVATE COMPANY LIMITED BY SHARES", "in_sgd": True}
QUESTIONS = {"age": "Age", "capital": "Paid-up capital", "days_overdue": "Overdue accounts", "officers": "Officers", "charges": "Secured debt",
             "auditor": "Auditor", "at_address": "Shared address", "former_names": "Earlier names", "division": "Industry"}
VERB = {"closed": "closed", "forced": "were closed by a court or creditors"}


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
        return "No flag stands out in the plain shares: every difference is within the margin of error."
    r = v.set_index("flag").loc[flag]
    name = SHORT[flag][0].lower() + SHORT[flag][1:]
    return f"Clearest gap: {name}. {percent(r['with'])} of these companies {VERB[outcome]}, against {percent(r['without'])} of the others."


def street_rows(v, outcome):
    """The flags from the worst down, each with one street of companies that have it and one of companies that do not."""
    v = v.assign(gap=v["with"] - v.without).sort_values("gap", ascending=False, ignore_index=True)
    of = 100 if v["with"].max() >= 0.1 else 1000  # a street of 100 cannot show 8 in 1,000
    suppliers = "ratio" not in v
    rows = []
    for r in v.to_dict("records"):
        if suppliers:
            low, high, low_other, high_other = (percent(r[k]) for k in ("low_with", "high_with", "low_without", "high_without"))
            note = (f"{r['hits_with']} of {r['n_with']:,} suppliers with the flag {VERB[outcome]}. The 95% interval is {low} to {high}, "
                    f"against {low_other} to {high_other} without it.")
        else:
            often = "about as often" if r["ratio_low"] < 1 < r["ratio_high"] else f"{r['ratio']:.2f} times as often"
            note = f"With age, industry and the other flags held equal, these companies {VERB[outcome]} {often}."
        rows.append({
            "label": r["label"], "with": r["with"], "without": r["without"], "value": percent(r["with"]), "note": note, "meaning": MEANING[r["flag"]],
            **({"low": r["low_with"], "high": r["high_with"]} if suppliers else {}),
            "streets": [{"title": title, "flag": side == "with", "closed": round(of * r[side]), "of": of, "count": f"{of * r[side]:.0f}",
                         "rest": f"of {of:,} {VERB[outcome]}"} for side, title in (("with", "With the flag"), ("without", "Without it"))]})
    top = 1.0 if of == 100 else float(v[["high_with", "without"] if suppliers else ["with", "without"]].max().max())
    flag = stands_out(v)
    return {"rows": rows, "top": top, "selected": 0 if flag is None else int(v.index[v.flag == flag][0])}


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


def closed_share(v):
    """All companies, from the shares with and without any one flag."""
    r = v.iloc[0]
    return (r["with"] * r.n_with + r.without * r.n_without) / (r.n_with + r.n_without)


def checklist(results):
    """Of 100 companies that were later wound up, how many are among the 10% that look worst."""
    rows = []
    for key, title in (("count", "Counting red flags"), ("chance", "Picking at random"), ("boosting", "A model on the same register")):
        m = results["forced"]["models"].get(key)
        rows.append({"key": key, "title": title, "found": round(100 * m["found_in_top_10"]) if m else 10,
                     "interval": "{:.0f} to {:.0f}".format(*(100 * x for x in m["found_in_top_10_interval"])) if m else None})
    return rows


def directions(v):
    """Whether a flag clearly goes with more or fewer closings once the other flags, age and industry are held equal."""
    points = pd.Series("No clear difference", v.index).mask(v.ratio_low > 1, "More often").mask(v.ratio_high < 1, "Less often")
    return v.assign(points=points).sort_values("ratio", ascending=False, ignore_index=True)
