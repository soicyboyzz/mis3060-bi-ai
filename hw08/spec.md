# HW8 App Spec: Wildcat Capital Insights

**Request from the managing director:** *"Give us one app where we can see how the firm, each advisor and each client is doing, and trust the numbers."*

The app rebuilds the Assignment 7 Power BI report (`hw07/dashboard/hw07.pbix`) in Streamlit, with the same questions and the same verified numbers, and adds advisor and client drill-downs. Every KPI comes from `wildcat/metrics.py` and is tested against the Assignment 6/7 values.

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| **Growth Overview** | Managing director, firm leadership | Where did this year's AUM growth come from (markets or new money), and which tiers and regions drove it? |
| **Advisor Explorer** | Managing director, practice leads, advisors | Which advisors price above or below the firm, and how is one advisor's book doing? |
| **Client Explorer** | Advisors, client-service staff | Which clients fit a profile, and is one client's portfolio beating its benchmark? |
| **About** | Anyone checking the numbers | How is each KPI defined, what are the data's limits, and what does the audited 2024 summary say? |

## 2. Design from Power BI

The Assignment 7 page screenshots are in `design/`:
- `design/powerbi_page1_growth_drivers.png` (Page 1, Growth Drivers)
- `design/powerbi_page2_segment_detail.png` (Page 2, Segment Detail, after a drill-through on UHNW)

The full visual-by-visual mapping is in **`design/powerbi_to_streamlit_map.md`**. In summary:

| Power BI (Assignment 7) | Streamlit (Assignment 8) |
|---|---|
| Report page *Growth Drivers* | App page **Growth Overview** (`app_pages/growth_overview.py`) |
| Report page *Segment Detail* (drill-through on tier) | Tier view = sidebar tier filter on Growth Overview. Its top-10 table and cards become the **Advisor Explorer** drill-down; the client list becomes the **Client Explorer** |
| 4 KPI cards | `st.metric` × 4 (with `border=True`, YoY delta on Ending AUM) |
| Year slicer, risk-profile slicer | Sidebar `selectbox` (Year) + `multiselect` (Tier, Region). Risk profile moves to a Client Explorer page filter |
| Waterfall (prior-year AUM → flows → market → total) | Plotly `go.Bar` with `base=` (a hand-built waterfall, so only the net-flows bar gets the accent colour) |
| Stacked bars by tier and by region | Plotly horizontal stacked bars (`barmode="relative"`), sorted by total growth |
| Dynamic insight titles (DAX `Title Bridge`, `Title Tier Split`, `Title Region Split`) | f-string headlines computed from `metrics.py` (same logic, incl. the loss-year and first-year wording) |
| Market Change caveat text box | `st.caption` under the cards |
| Top-10 table with conditional formatting | `st.dataframe` + `st.column_config` (no pandas Styler) |
| Dynamic alt text | Not needed: Streamlit text and titles are already readable by screen readers; hover templates give exact values |

**Added beyond Power BI:** AUM trend line on the overview; advisor scorecard with fee-rate gap vs firm and a flag; advisor drill-down (KPIs, trend, top 10 clients); full client list with page filters and a CSV download; client detail (return vs. benchmark, suspect months marked); About page with definitions and an audited summary; pytest tests on every KPI.

**Changed, and why:**
- **Drill-through → sidebar filter.** Streamlit has no right-click drill-through. Choosing a tier in the sidebar gives the same view, and the filter caption on every page makes the selection visible (in Power BI the drill-through filter was in a side well).
- **Colour.** The Power BI page used orange for flows and blue for market change. The app uses **one accent** (blue) for net flows, the part the question is about, and grey for context (Week 11: one accent colour).
- **Region is a filter too.** Power BI showed region only as a chart; here it is a shared sidebar filter, so every page can be cut by region.
- **2020 and empty selections.** Power BI showed blanks; the app explains them (`st.info` for the first year, `st.warning` + `st.stop()` for empty filters).

## 3. Data plan

| Table (built in `wildcat/data.py`) | Grain | Used by |
|---|---|---|
| `build_monthly()` | month × client tier × advisor: **4,500 rows** (60 × 3 × 25). Region joins from the advisor on the fact row | Growth Overview, Advisor Explorer (scorecard, KPIs, trend), About (audit) |
| `client_snapshots()` | client × month: **129,547 rows** with client name, tier, risk profile, advisor, region, benchmark name | Advisor Explorer (top 10 clients), Client Explorer |

Both are built once and cached (`@st.cache_data` in `streamlit_app.py`); pages never read the raw CSVs.

**Balances** (read at the last month in the selection, never summed across months): `aum` → Ending AUM, Ending AUM LY, Avg AUM per Client; `clients` → Ending Clients; `alpha_num` / `alpha_den` → AUM-Weighted Alpha (non-suspect rows only); client-level `aum`, `return_ytd`, `benchmark_return_ytd`, `active_alpha_ytd` (YTD values are point-in-time too).

**Flows** (summed over the selection): `deposits`, `withdrawals`, `net_flows` (= Deposits − Withdrawals only), `fees`, `aum_basis`.

**Rates** (recomputed from sums, never averaged): AUM YoY %, Organic Growth Rate, Market Change Rate, Effective Fee Rate (bps), Fee Yield (bps), weighted alpha.

## 4. Shared state

| Filter | Where | Key in `st.session_state` | Applies to |
|---|---|---|---|
| Year (default 2024) | Sidebar, `streamlit_app.py` | `year` | All pages |
| Client tier (default all) | Sidebar | `tiers` | All pages |
| Region (default all) | Sidebar | `regions` | All pages |
| Advisor to drill into | Advisor Explorer | `advisor_pick` | That page |
| Risk profile, Year-end AUM range, Exclude suspect returns | Client Explorer | `ce_risk`, `ce_aum`, `ce_suspect` | That page |
| Client for the detail view | Client Explorer | `ce_client` | That page |

The sidebar widgets live in the entry point, which runs on every page, so their values persist when the user switches pages. Every page starts with a caption naming the active filters. If a saved page-level choice (an advisor or client) is filtered out, the page falls back to the largest one instead of failing.
