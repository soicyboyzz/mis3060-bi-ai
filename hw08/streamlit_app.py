"""Wildcat Capital Insights: entry point.

Page config, load the data once (cached), the shared sidebar filters, and st.navigation.
Run from hw08/:  streamlit run streamlit_app.py
"""
import streamlit as st

from wildcat import data
from wildcat.ui import Filters

st.set_page_config(page_title="Wildcat Capital Insights", page_icon=":material/insights:", layout="wide")


@st.cache_data(show_spinner="Loading Wildcat Capital data…")
def load_app_data():
    """Read the six CSVs once and return the two aggregated tables the pages use."""
    t = data.load_tables()
    return data.build_monthly(t), data.client_snapshots(t)


monthly, clients = load_app_data()

# ---- shared sidebar: stored with key= so the selections persist across pages ----
years = sorted(monthly["year"].unique())
tiers = ["Retail", "HNW", "UHNW"]
regions = sorted(monthly["region"].unique())

with st.sidebar:
    st.header("Filters")
    st.selectbox("Year", years, index=years.index(2024), key="year")
    st.multiselect("Client tier", tiers, default=tiers, key="tiers")
    st.multiselect("Region", regions, default=regions, key="regions")
    st.caption("These filters apply to every page. AUM is the balance at the last month of the year; "
               "flows and fees are summed over the year.")

f = Filters(year=st.session_state["year"], tiers=st.session_state["tiers"], regions=st.session_state["regions"],
            all_tiers=tiers, all_regions=regions)

# segment = tier + region filters, all years (needed for prior year and trends); year = segment in the year
seg = monthly[monthly["client_tier"].isin(f.tiers) & monthly["region"].isin(f.regions)]
st.session_state["ctx"] = {
    "filters": f,
    "monthly": monthly,
    "segment": seg,
    "year_df": seg[seg["year"] == f.year],
    "clients_all": clients,
    "clients": clients[clients["client_tier"].isin(f.tiers) & clients["region"].isin(f.regions)],
}

pg = st.navigation([
    st.Page("app_pages/growth_overview.py", title="Growth Overview", icon=":material/trending_up:", default=True),
    st.Page("app_pages/advisor_explorer.py", title="Advisor Explorer", icon=":material/badge:"),
    st.Page("app_pages/client_explorer.py", title="Client Explorer", icon=":material/person_search:"),
    st.Page("app_pages/about.py", title="About", icon=":material/info:"),
])
pg.run()
