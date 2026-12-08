# Power BI → Streamlit map

Source: `hw07/dashboard/hw07.pbix`. Screenshots: `powerbi_page1_growth_drivers.png`, `powerbi_page2_segment_detail.png`. Side-by-side of Page 1 and its Streamlit page: `side_by_side_growth.png`.

Legend: **Same** = rebuilt as is · **Changed** = rebuilt differently (reason given) · **Added** = new in Streamlit

## Page 1: Growth Drivers → Growth Overview (`app_pages/growth_overview.py`)

| Power BI visual | Measures / fields | Streamlit element | Status |
|---|---|---|---|
| Page title "Where did AUM growth come from…" | n/a | `st.title` + `st.caption` with active filters + insight `st.subheader` | Changed: the headline is the insight itself (from the `Title Bridge` logic) |
| Year slicer (`dim_date[year]`, 2024) | `dim_date[year]` | Sidebar `st.selectbox`, `key="year"` | Same |
| Risk-profile slicer | `dim_client[risk_profile]` | Client Explorer page filter (`key="ce_risk"`) | Changed: risk is a client attribute; the overview uses Tier and Region instead |
| Card: Ending AUM, YoY comparison | `[Ending AUM]`, `[AUM YoY %]` | `st.metric(..., delta=YoY)` | Same |
| Card: Net Flows | `[Net Flows]` | `st.metric` | Same |
| Card: Market Change | `[Market Change]` | `st.metric` | Same |
| Card: Organic Growth Rate | `[Organic Growth Rate]` | `st.metric` | Same |
| Market Change caveat text box | n/a | `st.caption` | Same |
| Waterfall (prior-year AUM, flows, market, total) | `Bridge Step`, `[Bridge Value]` | Plotly `go.Bar` with `base=` | Changed: per-bar colour, so only net flows uses the accent |
| Stacked bars: growth split by tier (points) | `[Organic Growth Rate]`, `[Market Change Rate]` by `client_tier` | Plotly horizontal `barmode="relative"`, sorted by total growth | Same content; one accent |
| Stacked bars: growth split by region | same, by `dim_advisor[region]` | same chart function | Same |
| Dynamic alt text (fx) | `Alt Card …` measures | Not needed (text is native HTML; hover shows exact values) | Changed |
| n/a | monthly `aum` | Plotly line: AUM trend 2020–2024, selected year shaded | **Added** |

## Page 2: Segment Detail (drill-through on tier) → split across the explorers

| Power BI visual | Measures / fields | Streamlit element | Status |
|---|---|---|---|
| Drill-through on `client_tier`, Keep all filters | `dim_client[client_tier]` | Sidebar `st.multiselect` "Client tier" (`key="tiers"`), shared by all pages | Changed: no right-click in Streamlit; the selection persists across pages instead |
| Dynamic subtitle (`Title Segment`) | `SELECTEDVALUE` | `filter_caption()` on every page | Same purpose |
| Cards: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield, AUM-Weighted Alpha + Alpha Signal | HW6 measures | Advisor drill-down `st.metric` row (Ending AUM, clients, net flows, fee rate, weighted alpha + signal); all functions in `metrics.py` | Changed: shown per advisor |
| Segment AUM trend | `[Ending AUM]` by month | Advisor trend line (Advisor Explorer) and firm/segment trend (Growth Overview) | Same |
| Top-10 clients table, conditional formatting | `dim_client[Client]`, Top N 10 | `st.dataframe` + `st.column_config` (Advisor Explorer, per advisor) | Changed: per advisor; title gives the top-10 share |
| Tier waterfall (round 2) | Bridge | Growth Overview waterfall with a tier selected in the sidebar | Same |
| Back button | n/a | `st.navigation` menu | Changed |
| n/a | n/a | Advisor scorecard (fee-rate gap vs firm, flag), client list with filters and CSV download, client vs benchmark chart | **Added** |
