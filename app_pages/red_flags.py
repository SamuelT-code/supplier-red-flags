import altair as alt
import pandas as pd
import streamlit as st

from view import flag_view, headline, percent

OUTCOMES = {"closed": "Any closing", "forced": "Closed by a court or creditors"}
GROUPS = {"all": "All companies", "suppliers": "Government suppliers"}

st.title("Which red flags are worth checking?")
with st.container(horizontal=True, gap="medium"):
    group = st.segmented_control("Companies", list(GROUPS), default="all", required=True, format_func=GROUPS.get, key="group")
    outcome = st.segmented_control(
        "What happened", list(OUTCOMES), default="closed", required=True, format_func=OUTCOMES.get, key="outcome",
        help="Most companies that close are struck off or wind up by choice. The second option only counts the ones wound up by a court "
             "or by creditors, or run by a receiver.")
v = flag_view(group, outcome)
line = headline(v, outcome)
st.subheader(line)
if group == "all":
    st.markdown(f"{v.total[0]:,} companies that were live in the old register (August 2019 to February 2020), by what it said about them then. "
                "The share is how many had closed by November 2026.")
else:
    st.markdown(f"{v.n_with[0] + v.n_without[0]:,} companies that won a tender between April 2021 and March 2026. "
                "The share is how many closed after their first award. The thin lines are 95% intervals.")

accent, grey, ink = st.get_option("theme.primaryColor"), "#8b8f9c", st.get_option("theme.textColor")
order = v.assign(gap=v["with"] - v["without"]).sort_values("gap", ascending=False).label.tolist()
names = {"with": "With the flag", "without": "Without it"}
long = pd.concat([pd.DataFrame({"label": v.label, "side": names[s], "share": v[s], "low": v[f"low_{s}"], "high": v[f"high_{s}"],
                                "companies": v[f"n_{s}"]}) for s in names])
long["text"] = long.share.map(percent)
y = alt.Y("label:N", sort=order, title=None, axis=alt.Axis(labelLimit=260, labelFontSize=14, labelColor=ink, labelFlush=False, ticks=False, domain=False, grid=False))
x = alt.X("share:Q", title=None, scale=alt.Scale(zero=True, nice=True), axis=alt.Axis(format="%", tickCount=5, labelFontSize=13, labelFlush=False))
color = alt.Color("side:N", title=None, sort=list(names.values()), scale=alt.Scale(domain=list(names.values()), range=[accent, grey]),
                  legend=alt.Legend(orient="top", direction="vertical", labelFontSize=14, symbolSize=140, symbolOpacity=1))
tip = [alt.Tooltip("label", title="Flag"), alt.Tooltip("side", title="Group"), alt.Tooltip("text", title="Closed"),
       alt.Tooltip("companies", title="Companies", format=",")]
dots = dict(size=190, opacity=1, stroke=st.get_option("theme.backgroundColor"), strokeWidth=2)
if group == "suppliers":
    # few companies closed, so each group gets its own line with its interval
    base = alt.Chart(long).encode(y=y, yOffset=alt.YOffset("side:N", sort=list(names.values())), color=color)
    layers = [base.mark_rule(strokeWidth=2).encode(x="low:Q", x2="high:Q"), base.mark_circle(**dots).encode(x=x, tooltip=tip)]
else:
    layers = [alt.Chart(v).mark_rule(strokeWidth=3, color="#cfd3de").encode(y=y, x=alt.X("with:Q"), x2="without:Q"),
              alt.Chart(long).mark_circle(**dots).encode(y=y, x=x, color=color, tooltip=tip)]
st.altair_chart(alt.layer(*layers).properties(height=alt.Step(18 if group == "suppliers" else 38)).configure_view(stroke=None), alt=line, key="flags")

with st.expander("Numbers"):
    show = pd.DataFrame({"Flag": v.label, "Companies with it": v.n_with, "Closed with it": 100 * v["with"], "Closed without it": 100 * v["without"]})
    columns = {c: st.column_config.NumberColumn(c, format="%.1f%%") for c in ("Closed with it", "Closed without it")}
    if group == "all":
        show["How many times as often"] = v.ratio
        columns["How many times as often"] = st.column_config.NumberColumn(
            format="%.2f", help="After holding the other flags, the age and the industry of the companies equal.")
    st.dataframe(show.sort_values("Closed with it", ascending=False), hide_index=True, column_config=columns, alt="Share closed with and without each flag")
