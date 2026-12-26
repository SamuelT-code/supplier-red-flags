import json

import altair as alt
import pandas as pd
import streamlit as st

from street import street
from view import ROOT, checklist, directions, flag_view

COLOURS = {"More often": "#f0b440", "No clear difference": "#8ea6b3", "Less often": "#6fc7a2"}


@st.cache_data
def load():
    return json.loads((ROOT / "reports/test_results.json").read_text()), directions(flag_view("all", "forced"))


results, flags = load()
forced, closed = results["forced"], results["closed"]["models"]
found = checklist(results)
count, chance, model = (r["found"] for r in found)
st.title("Do red flag checklists work?")
st.subheader(f"{'Not' if count < chance else 'Yes'} for the closings a buyer fears. Counting flags finds {count} of 100, and picking at random finds {chance}.")
st.markdown(f"Take the 10% of companies that look worst. How many of those that were later wound up by a court or creditors are among them? "
            f"Each street stands for 100 such companies, and a flag marks the ones that were found.")
for box, r in zip(st.columns(3, gap="medium"), found):
    with box:
        street([{"streets": [{"title": r["title"], "count": r["found"], "rest": "of 100 found", "closed": 100, "of": 100, "found": r["found"], "kind": "search",
                              "alt": f"{r['title']}: {r['found']} of 100 found"}]}], key=r["key"])
        st.caption(f"95% interval {r['interval']}" if r["interval"] else "What luck alone gives")
st.caption(f"Tested on {forced['companies']:,} companies that the model had not seen, of which {round(forced['share'] * forced['companies']):,} were wound up by a court or creditors. "
           f"As a ranking, counting flags has an AUC of {forced['models']['count']['auc']:.2f} and the model {forced['models']['boosting']['auc']:.2f}, where 0.50 is a coin flip.")

less = int((flags.points == "Less often").sum())
st.header("Why counting fails")
left, right = st.columns([4, 7], gap="large")
with left:
    st.markdown(f"A checklist treats every flag as bad news. For these closings, {less} of the {len(flags)} point the other way.")
    st.markdown("Companies without an auditor or with almost no capital were wound up about half as often. Many of them probably never traded much, and a company that "
                "does not trade has few creditors. They do close often, but quietly.")
    st.markdown("Secured debt is the flag to look at. It means that a lender has a claim on what the company owns.")
with right:
    flags["label"] = flags.label.str.split(" (", regex=False).str[0]
    y = alt.Y("label:N", sort=flags.label.tolist(), title=None, axis=alt.Axis(labelFontSize=14, labelLimit=230, labelFlush=False, ticks=False, domain=False))
    times = "Times as often wound up"
    x = alt.X("ratio:Q", title=times, scale=alt.Scale(type="log", domain=[0.4, 3], nice=False),
              axis=alt.Axis(values=[0.5, 1, 2, 3], format="~g", labelFontSize=13, titleFontSize=13))
    colour = alt.Color("points:N", title=None, legend=None, scale=alt.Scale(domain=list(COLOURS), range=list(COLOURS.values())))
    tips = [alt.Tooltip("label", title="Flag"), *(alt.Tooltip(c, title=t, format=".2f") for c, t in (("ratio", "Times as often"), ("ratio_low", "From"), ("ratio_high", "To")))]
    base = alt.Chart(flags)
    st.altair_chart((alt.Chart(pd.DataFrame({"ratio": [1]})).mark_rule(color="#8ea6b3", strokeDash=[2, 5]).encode(x=x)
                     + base.mark_rule(strokeWidth=3).encode(y=y, x=alt.X("ratio_low:Q", title=times), x2="ratio_high:Q", color=colour)
                     + base.mark_point(size=130, filled=True, opacity=1).encode(y=y, x=x, color=colour, tooltip=tips)
                     ).properties(height=alt.Step(34)).configure_view(stroke=None), alt="How much more or less often companies with each flag were wound up")
    st.caption("Yellow is clearly more often, green clearly less often, grey could go either way. The other flags, age and industry are held equal, and the lines are 95% intervals.")

st.header("A score that was too good")
today, before = closed["one download"]["auc"], closed["published columns"]["auc"]
st.markdown(f"The easy way to build this is to download today's register once and predict who has closed. That model reaches an AUC of **{today:.2f}**, close to perfect, "
            "and it means nothing. A closed company stops filing, so its next due date stays in the past, and that date alone gives it away. "
            f"With the same columns from the register as it was before, the AUC is **{before:.2f}**. That is why this project needed an old copy.")
st.page_link("app_pages/profile.py", label="Try the model on a profile of your own")
