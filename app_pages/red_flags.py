import pandas as pd
import streamlit as st

from street import night, street
from view import closed_share, flag_view, headline, street_rows

OUTCOMES = {"closed": "Any closing", "forced": "By a court or creditors"}
GROUPS = {"all": "All companies", "suppliers": "Government suppliers"}
DARK = {("all", "closed"): "had closed by November 2026, most of them struck off or wound up by choice",
        ("all", "forced"): "had been wound up by a court or by creditors, or were run by a receiver, by November 2026",
        ("suppliers", "closed"): "closed after their first award",
        ("suppliers", "forced"): "were wound up by a court or by creditors, or run by a receiver, after their first award"}

everyone = flag_view("all", "closed")
st.title("Which red flags are worth checking?")
with st.container(key="lead"):
    st.markdown(f"Before signing with a supplier, buyers look for warning signs in the company register. This is what became of {everyone.total[0]:,} "
                f"Singapore companies: seven years later, about {round(10 * closed_share(everyone))} in 10 had closed.")
night()
finding = st.container(key="finding")
with st.container(horizontal=True, vertical_alignment="center", gap="small", key="ask"):
    st.markdown("Look at", width="content")
    group = st.segmented_control("Companies", list(GROUPS), default="all", required=True, format_func=GROUPS.get, key="group", label_visibility="collapsed")
    st.markdown("and count", width="content")
    outcome = st.segmented_control("What happened", list(OUTCOMES), default="closed", required=True, format_func=OUTCOMES.get, key="outcome",
                                   label_visibility="collapsed")
v = flag_view(group, outcome)
view = street_rows(v, outcome)
shops = f"Each shop stands for one company in {view['rows'][0]['streets'][0]['of']:,}. The dark ones {DARK[group, outcome]}."
with finding:
    st.subheader(headline(v, outcome))
    if group == "all":
        st.markdown(f"All {v.total[0]:,} were live in the old register (August 2019 to February 2020), and are sorted by what it said about them then. "
                    f"{shops}")
    else:
        st.markdown(f"{v.n_with[0] + v.n_without[0]:,} companies that won a tender between April 2021 and March 2026. "
                    f"{shops} The thin lines are 95% intervals.")

street(key="flags", **view)

with st.expander("Numbers"):
    show = pd.DataFrame({"Flag": v.label, "Companies with it": v.n_with, "Closed with it": 100 * v["with"], "Closed without it": 100 * v["without"]})
    columns = {c: st.column_config.NumberColumn(c, format="%.1f%%") for c in ("Closed with it", "Closed without it")}
    if group == "all":
        show["How many times as often"] = v.ratio
        columns["How many times as often"] = st.column_config.NumberColumn(
            format="%.2f", help="After holding the other flags, the age and the industry of the companies equal.")
    st.dataframe(show.sort_values("Closed with it", ascending=False), hide_index=True, column_config=columns, alt="Share closed with and without each flag")
st.page_link("app_pages/checklist.py", label="See why counting red flags finds the wrong companies")
