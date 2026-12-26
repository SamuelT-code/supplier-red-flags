import json

import altair as alt
import pandas as pd
import streamlit as st

from model import features, load, predict
from street import street
from view import PROFILE, ROOT, in_100, moves

OVERDUE = {-183: "Not overdue", 60: "Up to 3 months late", 200: "3 to 12 months late", 700: "More than a year late"}
AUDITORS = {"none": "None", "other": "Yes, not a Big 4 firm", "Big 4": "Yes, a Big 4 firm"}
OUTCOMES = {"closed": "Any closing", "forced": "By a court or creditors"}
START = {k: int(v) if isinstance(v, float) else v for k, v in PROFILE.items()}
EXAMPLES = {"Typical supplier": {}, "New, with S$1 of capital": {"age": 0, "capital": 1, "officers": 1, "auditor": "none"},
            "Accounts over a year late": {"days_overdue": 700}}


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


def fill_in(answers):
    st.session_state.update(START | answers)


industries, results, suppliers = published()
for k, answer in START.items():
    st.session_state.setdefault(k, answer)
st.title("How risky is this profile?")
st.markdown("Fill in what the register says about a company. The answers start at a typical government supplier.")

with st.container(horizontal=True, gap="small"):
    for name, answers in EXAMPLES.items():
        st.button(name, on_click=fill_in, args=(answers,))

left, right = st.columns([5, 6], gap="medium")
with left:
    a, b = st.columns(2)
    p = dict(PROFILE)
    p["age"] = float(a.number_input("Years since registration", 0, 100, key="age"))
    p["capital"] = float(b.number_input("Paid-up capital (S$)", 0, 1_000_000_000, step=10_000, key="capital"))
    p["days_overdue"] = a.selectbox("Annual accounts", list(OVERDUE), format_func=OVERDUE.get, key="days_overdue")
    p["officers"] = b.number_input("Officers", 1, 30, key="officers", help="Directors, the secretary and other registered officers.")
    p["auditor"] = a.selectbox("Auditor on record", list(AUDITORS), format_func=AUDITORS.get, key="auditor")
    p["charges"] = b.number_input("Registered charges", 0, 200, key="charges", help="Loans secured on what the company owns.")
    p["at_address"] = a.number_input("Live companies at its unit", 1, 2500, key="at_address")
    p["former_names"] = b.number_input("Earlier names", 0, 15, key="former_names")
    p["division"] = st.selectbox("Industry", list(industries.index), format_func=industries.get, key="division")

row = pd.DataFrame([p])
chance = {o: float(score(o)(row)[0]) for o in OUTCOMES}
with right, st.container(horizontal=True, wrap=False, gap="medium", key="result"):
    for o, of in (("closed", 100), ("forced", 1000)):
        with st.container():
            st.metric(OUTCOMES[o], in_100(chance[o]))
            street([{"streets": [{"closed": round(of * chance[o]), "of": of, "kind": "tight", "alt": f"{of * chance[o]:.0f} of {of:,} similar companies closed"}]}], key=o)
            st.caption(f"Average company: {in_100(results[o]['share'])}" + (". Drawn as 1,000 shops." if of == 1000 else ""))

about, why = st.columns([5, 6], gap="medium")
with about:
    closed, forced = (suppliers[o]["groups"]["all"] for o in OUTCOMES)
    st.markdown(f"These are the shares of similar companies that closed within about seven years, from 2019-20 to November 2026. If the company has already "
                f"won a government tender, the first number is far too high: {closed['observed']} suppliers closed where their profiles predicted "
                f"{closed['expected']:.0f}. The second held up: {forced['observed']} against {forced['expected']:.0f}.")
    bare = suppliers["forced"]["groups"]["no_auditor"]
    if p["auditor"] == "none":
        st.markdown(f"Suppliers without an auditor are an exception. {bare['observed']} of them were closed by a court or creditors where "
                    f"{bare['expected']:.0f} were expected, so for a supplier the second number is too low.")
with why:
    outcome = st.segmented_control("What moves the number", list(OUTCOMES), default="closed", required=True, format_func=OUTCOMES.get, key="moves")
    m = moves(p, PROFILE, score(outcome))
    if m.empty:
        st.markdown("Change an answer, or start from an example, to see how much it matters.")
    else:
        m["side"] = m.points.gt(0).map({True: "Raises it", False: "Lowers it"})
        m["text"] = m.points.map(lambda v: f"{v:+.0f}" if abs(v) >= 10 else f"{v:+.1f}")
        first = m.iloc[0]
        note = f"{first.question} moves the chance the most, by {first.text} points."
        y = alt.Y("question:N", sort=m.question.tolist(), title=None, axis=alt.Axis(labelFontSize=14, ticks=False, domain=False, labelLimit=200))
        bars = alt.Chart(m).mark_bar(height=18, cornerRadiusEnd=0).encode(
            y=y, x=alt.X("points:Q", title="Percentage points", axis=alt.Axis(tickCount=3, labelFontSize=13)),
            color=alt.Color("side:N", title=None, legend=alt.Legend(orient="top", labelFontSize=14),
                            scale=alt.Scale(domain=["Raises it", "Lowers it"], range=["#f0b440", "#6fc7a2"])),
            tooltip=[alt.Tooltip("question", title="Answer"), alt.Tooltip("text", title="Points")])
        st.altair_chart(bars.properties(height=alt.Step(34)).configure_view(stroke=None), alt=note, key="moves_chart")
        st.caption("Each bar puts one answer back to the typical supplier's and leaves the rest. The bars do not add up, because the answers interact.")
st.page_link("app_pages/suppliers.py", label="See what happened to government suppliers")
