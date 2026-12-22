"""Which red flags are worth checking before signing with a supplier? Run with: make app"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))

st.set_page_config(page_title="Supplier red flags", layout="wide")
page = st.navigation([
    st.Page("app_pages/red_flags.py", title="Red flags", default=True,
            help="How often companies with and without each red flag closed between 2020 and 2026."),
    st.Page("app_pages/profile.py", title="Check a profile",
            help="Describe a company and see how often companies like it closed."),
    st.Page("app_pages/suppliers.py", title="Government suppliers",
            help="What happened to companies after they won a government tender, with a searchable list."),
], position="top")
page.run()

st.divider()
st.caption(
    "A closing is not wrongdoing, and many are voluntary. Contains information from ACRA Information on Corporate Entities (February 2020 "
    "and December 2026 releases) and Government Procurement via GeBIZ, accessed on 22 December 2026 from data.gov.sg and made available "
    "under the terms of the Singapore Open Data Licence version 1.0 https://data.gov.sg/open-data-licence. "
    "Not affiliated with ACRA, the Ministry of Finance or GeBIZ.")
