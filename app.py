"""Which red flags are worth checking before signing with a supplier? Run with: make app"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))

st.set_page_config(page_title="Supplier red flags", page_icon=":material/storefront:", layout="wide")
st.html(Path(__file__).parent / "app_data/style.css")
pages = [
    st.Page("app_pages/red_flags.py", title="Red flags", default=True),
    st.Page("app_pages/checklist.py", title="Checklists"),
    st.Page("app_pages/profile.py", title="Check a profile"),
    st.Page("app_pages/suppliers.py", title="Suppliers"),
]
page = st.navigation(pages, position="hidden")
with st.container(horizontal=True, vertical_alignment="center", gap="small", key="nav"):
    with st.container(key="brand", width="content"):
        st.markdown("**Supplier red flags**", width="content")
    for p in pages:
        with st.container(key="here" if p.title == page.title else None, width="content"):
            st.page_link(p)
page.run()

with st.container(key="foot"):
    st.caption(
        "A closing is not wrongdoing, and many are voluntary. Contains information from ACRA Information on Corporate Entities (releases of "
        "September 2019 to February 2020 and of December 2026) and Government Procurement via GeBIZ, accessed on 22 December 2026 from data.gov.sg and made available "
        "under the terms of the Singapore Open Data Licence version 1.0 https://data.gov.sg/open-data-licence. "
        "Not affiliated with ACRA, the Ministry of Finance or GeBIZ.")
