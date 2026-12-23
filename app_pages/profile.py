import json

import altair as alt
import pandas as pd
import streamlit as st

from model import features, load, predict
from view import PROFILE, ROOT, in_100, moves

OVERDUE = {-183: "Not overdue", 60: "Up to 3 months late", 200: "3 to 12 months late", 700: "More than a year late"}
AUDITORS = {"none": "None", "other": "Yes, not a Big 4 firm", "Big 4": "Yes, a Big 4 firm"}
OUTCOMES = {"closed": "Any closing", "forced": "Closed by a court or creditors"}


@st.cache_resource(show_spinner="Loading the models...")
def models():
    return {o: load(o) for o in OUTCOMES}


@st.cache_data
def published():
    industries = pd.read_csv(ROOT / "app_data/industries.csv", dtype=str).set_index("division").industry.sort_values()
    results, suppliers = (json.loads((ROOT / f"reports/{f}.json").read_text()) for f in ("test_results", "suppliers"))
    return industries, results, suppliers


def score(outcome):
    return lambda rows: predict(models()[outcome], features(rows))


industries, results, suppliers = published()
st.title("How risky is this profile?")
st.markdown("Fill in what the register says about a company. The answers start at a typical government supplier.")

left, right = st.columns([5, 6], gap="large")
with left:
    a, b = st.columns(2)
    p = dict(PROFILE)
    p["age"] = float(a.number_input("Years since registration", 0, 100, int(PROFILE["age"])))
    p["capital"] = float(b.number_input("Paid-up capital (S$)", 0, 1_000_000_000, int(PROFILE["capital"]), step=10_000))
    p["days_overdue"] = a.selectbox("Annual accounts", list(OVERDUE), format_func=OVERDUE.get)
    p["officers"] = b.number_input("Officers", 1, 30, PROFILE["officers"], help="Directors, the secretary and other registered officers.")
    p["auditor"] = a.selectbox("Auditor on record", list(AUDITORS), index=1, format_func=AUDITORS.get)
    p["charges"] = b.number_input("Registered charges", 0, 200, 0, help="Loans secured on what the company owns.")
    p["at_address"] = a.number_input("Live companies at its unit", 1, 2500, PROFILE["at_address"])
    p["former_names"] = b.number_input("Earlier names", 0, 15, 0)
    p["division"] = st.selectbox("Industry", list(industries.index), index=list(industries.index).index(PROFILE["division"]), format_func=industries.get)

row = pd.DataFrame([p])
chance = {o: float(score(o)(row)[0]) for o in OUTCOMES}
with right:
    c, d = st.columns(2)
    for box, o in ((c, "closed"), (d, "forced")):
        box.metric(OUTCOMES[o], in_100(chance[o]))
        box.caption(f"Average company: {in_100(results[o]['share'])}")
    closed, forced = (suppliers[o]["groups"]["all"] for o in OUTCOMES)
    st.markdown(f"These are the shares of similar companies that closed within about seven years, from 2019-20 to November 2026. If the company has already "
                f"won a government tender, the first number is far too high: {closed['observed']} suppliers closed where their profiles predicted "
                f"{closed['expected']:.0f}. The second held up: {forced['observed']} against {forced['expected']:.0f}.")
    bare = suppliers["forced"]["groups"]["no_auditor"]
    if p["auditor"] == "none":
        st.markdown(f"Suppliers without an auditor are an exception. {bare['observed']} of them were closed by a court or creditors where "
                    f"{bare['expected']:.0f} were expected, so for a supplier the second number is too low.")

    outcome = st.segmented_control("What moves the number", list(OUTCOMES), default="closed", required=True, format_func=OUTCOMES.get, key="moves")
    m = moves(p, PROFILE, score(outcome))
    if m.empty:
        st.info("Change an answer to see how much it matters.")
    else:
        m["side"] = m.points.gt(0).map({True: "Raises it", False: "Lowers it"})
        m["text"] = m.points.map(lambda v: f"{v:+.0f}" if abs(v) >= 10 else f"{v:+.1f}")
        first = m.iloc[0]
        note = f"{first.question} moves the chance the most, by {first.text} points."
        y = alt.Y("question:N", sort=m.question.tolist(), title=None, axis=alt.Axis(labelFontSize=14, ticks=False, domain=False, labelLimit=200))
        bars = alt.Chart(m).mark_bar(height=18, cornerRadiusEnd=4).encode(
            y=y, x=alt.X("points:Q", title="Percentage points", axis=alt.Axis(tickCount=3, labelFontSize=13)),
            color=alt.Color("side:N", title=None, legend=alt.Legend(orient="top", labelFontSize=14),
                            scale=alt.Scale(domain=["Raises it", "Lowers it"], range=[st.get_option("theme.primaryColor"), "#8b8f9c"])),
            tooltip=[alt.Tooltip("question", title="Answer"), alt.Tooltip("text", title="Points")])
        st.altair_chart(bars.properties(height=alt.Step(34)).configure_view(stroke=None), alt=note, key="moves_chart")
        st.caption("Each bar puts one answer back to the typical supplier's and leaves the rest. The bars do not add up, because the answers interact.")
