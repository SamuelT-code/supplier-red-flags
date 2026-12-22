import json

import altair as alt
import pandas as pd
import streamlit as st

from view import ROOT

NAMES = {"closed": "Any closing", "forced": "By a court or creditors"}
SHOWN = {"closed": ["closed", "forced"], "forced": ["forced"], "merged": ["left out"], "all": ["live", "closed", "forced", "left out"]}
SHOWN_NAMES = {"closed": "Closed", "forced": "Closed by a court or creditors", "merged": "Merged or converted", "all": "All suppliers"}


@st.cache_data
def load():
    s = pd.read_parquet(ROOT / "data/suppliers.parquet")
    for c in ("registered", "first_award", "last_award"):
        s[c] = pd.to_datetime(s[c])
    return json.loads((ROOT / "reports/suppliers.json").read_text()), s


results, suppliers = load()
closed, forced = (results[o]["groups"]["all"] for o in NAMES)
st.title("What happened to government suppliers?")
line = (f"They closed far less often than their profile suggests, but were wound up by courts and creditors "
        f"{'about as often' if forced['low'] < 1 < forced['high'] else 'more often' if forced['ratio'] > 1 else 'less often'}.")
st.subheader(line)
st.markdown(f"{closed['suppliers']:,} companies that were live in February 2020 and have won a tender since April 2021. *Expected* is the number of "
            "closings after the first award if they had closed as often as other companies with the same age, capital, filings and industry.")

accent, grey, ink = st.get_option("theme.primaryColor"), "#8b8f9c", st.get_option("theme.textColor")
d = pd.DataFrame([{"what": NAMES[o], "side": side, "n": results[o]["groups"]["all"][key]}
                  for o in NAMES for side, key in (("Expected", "expected"), ("Happened", "observed"))])
d["text"] = d.n.map("{:.0f}".format)
sides = ["Expected", "Happened"]
base = alt.Chart(d).encode(
    y=alt.Y("what:N", sort=list(NAMES.values()), title=None, scale=alt.Scale(paddingInner=0.35, paddingOuter=0.1),
            axis=alt.Axis(labelFontSize=14, labelColor=ink, labelLimit=220, ticks=False, domain=False)),
    yOffset=alt.YOffset("side:N", sort=sides, scale=alt.Scale(paddingInner=0.12)),
    x=alt.X("n:Q", title=None, axis=alt.Axis(tickCount=5, labelFontSize=13, labelFlush=False), scale=alt.Scale(domain=[0, 1.08 * d.n.max()])))
bars = base.mark_bar(cornerRadiusEnd=4).encode(
    color=alt.Color("side:N", title=None, sort=sides, scale=alt.Scale(domain=sides, range=[grey, accent]),
                    legend=alt.Legend(orient="top", labelFontSize=14)),
    tooltip=[alt.Tooltip("what", title="Kind"), alt.Tooltip("side", title="Number"), alt.Tooltip("text", title="Suppliers")])
labels = base.mark_text(align="left", dx=6, fontSize=14, color=ink).encode(text="text")
st.altair_chart(alt.layer(bars, labels).properties(height=170).configure_view(stroke=None), alt=line, key="expected")
st.caption(f"The 95% interval for the ratio is {closed['low']:.2f} to {closed['high']:.2f} for any closing and {forced['low']:.2f} to {forced['high']:.2f} "
           "for a court or creditors. A lower rate does not mean that tenders keep companies alive: a company that wins one is already trading.")

st.header("Find a supplier")
a, b = st.columns(2)
text = a.text_input("Name", placeholder="Part of the name", key="name")
shown = b.selectbox("Status in November 2026", list(SHOWN), format_func=SHOWN_NAMES.get, key="status")
s = suppliers[suppliers.outcome.isin(SHOWN[shown])]
if text:
    s = s[s.name.str.contains(text, case=False, regex=False)]
if s.empty:
    st.info("No supplier matches. Try fewer letters, or switch to All suppliers.")
else:
    st.dataframe(
        s.sort_values("last_award", ascending=False), hide_index=True, height=420, alt="Suppliers with their status and awards",
        column_order=["name", "uen", "status", "registered", "first_award", "last_award", "tenders"],
        column_config={
            "name": st.column_config.TextColumn("Supplier", width="medium"), "uen": "UEN",
            "status": st.column_config.TextColumn("Status in the register", width="large"),
            "registered": st.column_config.DateColumn("Registered", format="D MMM YYYY"),
            "first_award": st.column_config.DateColumn("First award", format="D MMM YYYY"),
            "last_award": st.column_config.DateColumn("Last award", format="D MMM YYYY"),
            "tenders": st.column_config.NumberColumn("Tenders won")})
    st.caption(f"{len(s):,} of {len(suppliers):,} companies linked to an award by their exact name. Status is from the register of 30 November 2026. "
               "The register gives no closing dates, so a contract may have ended long before.")
