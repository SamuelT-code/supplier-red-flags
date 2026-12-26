import json

import pandas as pd
import streamlit as st

from street import street
from view import ROOT, STATUS

NAMES = {"closed": "Any closing", "forced": "By a court or creditors"}
SHOWN = {"closed": ["closed", "forced"], "forced": ["forced"], "merged": ["left out"], "all": ["live", "closed", "forced", "left out"]}
SHOWN_NAMES = {"closed": "Closed or closing", "forced": "Court, creditors or receiver", "merged": "Merged or converted", "all": "All suppliers"}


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
st.markdown(f"{closed['suppliers']:,} companies that were live in 2019-20 and have won a tender since April 2021. *Expected* is the number of "
            "closings after the first award if they had closed as often as other companies with the same age, capital, filings and industry. "
            "Each shop is one supplier.")

for box, o, r in zip(st.columns(2, gap="large"), NAMES, (closed, forced)):
    expected, happened = round(r["expected"]), r["observed"]
    with box:
        street([{"label": NAMES[o], "streets": [
            {"title": "Expected", "count": expected, "rest": "suppliers", "closed": 0, "of": expected, "kind": "count ghost", "alt": f"{expected} expected"},
            {"title": "Happened", "count": happened, "rest": "suppliers", "closed": happened, "of": happened, "kind": "count", "alt": f"{happened} happened"}]}], key=o)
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
        column_order=["name", "status", "uen", "registered", "first_award", "last_award", "tenders"],
        column_config={
            "name": st.column_config.TextColumn("Supplier", width=270), "uen": "UEN",
            "status": st.column_config.TextColumn("Status in the register", width=330),
            "registered": st.column_config.DateColumn("Registered", format="D MMM YYYY"),
            "first_award": st.column_config.DateColumn("First award", format="D MMM YYYY"),
            "last_award": st.column_config.DateColumn("Last award", format="D MMM YYYY"),
            "tenders": st.column_config.NumberColumn("Tenders won")})
    st.caption(f"{len(s):,} of {len(suppliers):,} companies linked to an award by their exact name. Closed or closing includes companies in liquidation, about to be struck off or run by a receiver. "
               "The list is longer than the comparison above, which leaves out names starting with A and companies missing from the old register. "
               "Status is from the register of 30 November 2026. "
               "The register gives no closing dates, so a contract may have ended long before.")
with st.expander("What the statuses mean"):
    st.markdown("\n".join(f"- **{name}**: {meaning}" for name, meaning in STATUS.items()))
