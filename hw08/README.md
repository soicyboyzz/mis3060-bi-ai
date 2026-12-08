# HW8: Wildcat Capital Insights (Streamlit)

**Live app:** `https://<YOUR-APP>.streamlit.app` ← *replace after deploying (Part E)*

**Student:** Aiden James Dumm · MIS3060 Business Intelligence with AI · Villanova University

This extends my Assignment 7 Power BI report (*"Where did 2024 growth come from?"*) into a multi-page Streamlit app. It keeps the same questions and the same verified numbers, adds advisor and client drill-downs, and puts the KPI logic in a tested module.

## Pages

| Page | Question it answers | Replaces / extends (Assignment 7) |
|---|---|---|
| **Growth Overview** | Where did this year's AUM growth come from (markets or new money), and which tiers and regions drove it? | **Replaces Page 1, Growth Drivers**: 4 KPI cards, waterfall, split by tier and region, Market Change caveat. Adds an AUM trend. |
| **Advisor Explorer** | Which advisors price above or below the firm, and how is one advisor's book doing? | **Extends Page 2, Segment Detail**: the cards and top-10 table, now per advisor, plus a scorecard of all 25 advisors with fee-rate gap vs. firm and a flag |
| **Client Explorer** | Which clients fit a profile, and is one client beating its benchmark? | **Extends** the Page 2 top-10 table to every client: risk / AUM / suspect-return filters, a CSV download and a return-vs-benchmark detail view |
| **About** | How is each KPI defined, what are the data's limits, and what does the audited 2024 summary say? | New |

The shared sidebar filters (**Year, Client tier, Region**) apply to every page and persist when you switch pages. Each page starts with a caption naming the active filters. See `spec.md` and `design/powerbi_to_streamlit_map.md`.

## Structure

```
hw08/
├── streamlit_app.py         entry point: page config, cached load, shared sidebar, st.navigation
├── app_pages/               growth_overview.py · advisor_explorer.py · client_explorer.py · about.py
├── wildcat/
│   ├── data.py              load_tables · build_monthly (4,500 rows) · client_snapshots
│   ├── metrics.py           KPI functions (no Streamlit code)
│   └── ui.py                Streamlit helpers: filter caption, empty state, chart style
├── tests/test_metrics.py    13 pytest cases
├── conftest.py              empty: lets pytest import wildcat
├── data/wildcat/*.csv       the six Clean CSVs
├── design/                  Power BI screenshots, Power BI → Streamlit map, side-by-side image
├── screenshots/             one screenshot per page, 2024 defaults
├── .streamlit/config.toml   theme (also copied to the repo root for Community Cloud)
├── requirements.txt · .gitignore · spec.md · claude/ai_use_log.md
```

## Run locally

From `hw08/`:

```bash
python -m venv .venv
```

```bash
.venv\Scripts\activate
```

```bash
pip install -r requirements.txt pytest
```

```bash
streamlit run streamlit_app.py
```

## Tests

From `hw08/`, run `pytest -q` (or `python -m pytest -q`):

```
.............                                                            [100%]
13 passed in 1.72s
```

| Test | What it checks (expected values from HW6 / HW7 reconciliation rows) |
|---|---|
| `test_monthly_grain` | `build_monthly` has 4,500 rows, one per month × tier × advisor |
| `test_firm_kpis_2024` | Ending AUM $12,729,572,078.86 · Total Fees $48,714,005.93 · Net Flows $77,513,055.26 · Effective Fee Rate 45.5323 bps · Fee Yield 43.1543 bps |
| `test_growth_split_2024` | LY $10,644,971,737.00 · YoY 19.58% · Market Change $2,007,087,286.60 · Organic 0.728%; LY + flows + market = ending |
| `test_tier_growth_split_2024` ×3 | Ending AUM, Net Flows and Market Change for Retail, HNW and UHNW |
| `test_region_northeast_2024` | One region: Northeast Ending AUM and Organic Growth |
| `test_uhnw_segment_cards_2024` | HW7 Page 2 cards for UHNW: 244 clients, $39.54M avg, 36.14 bps, alpha 1.41% "In line" |
| `test_trap_ending_aum_is_not_sum_of_months` | **Trap:** Ending AUM = December balance, not the 12-month sum (which is more than 10× larger) |
| `test_trap_alpha_excludes_suspect_returns` | **Trap:** weighted alpha differs from a version that keeps suspect rows |
| `test_first_year_has_no_prior_year` | 2020: LY, YoY, Market Change and Organic are NaN (not 0); Ending AUM exists |
| `test_money_formats_negative_and_missing` | `-$1.2M` (sign first), `n/a` for NaN |
| `test_empty_slice_returns_nan` | An empty filter returns NaN / "n/a", not an error |

## App check: on-screen numbers vs. Assignment 6 and Power BI (Year 2024, all tiers, all regions, risk = all)

Screenshots: `screenshots/growth_overview.png`, `advisor_explorer.png`, `client_explorer.png`, `about.png`. Side by side with Power BI Page 1: `design/side_by_side_growth.png`.

| # | On screen (Streamlit) | Assignment 6 / 7 verified value (pandas) | Assignment 7 Power BI (`hw07.pbix`) | Match |
|---|---|---|---|---|
| 1 | Growth Overview · Ending AUM **$12.73B** (+19.6% vs 2023) | $12,729,572,078.86 (HW6 `measure_reconciliation.csv`, Ending AUM · Year 2024) | $12.73bn card, +19.6% vs Dec 2023 | Yes |
| 2 | Growth Overview · Net Flows **$77.5M** | $77,513,055.26 (HW6, Net Flows · Year 2024) | $77.51M card | Yes |
| 3 | Growth Overview · Market Change **$2.01B** | $2,007,087,286.60 (HW7 `kpi_reconciliation.csv`, Market Change · Year 2024) | $2.01bn card | Yes |
| 4 | Growth Overview · Organic Growth Rate **0.73%** | 0.007282 (HW7, Organic Growth Rate · Year 2024) | 0.73% card | Yes |
| 5 | Growth Overview · Retail split **9.9 of 19.1 points** | Organic 0.098670, YoY 0.191286 (HW7, 2024 \| Retail) | Tier bar: 9.9% flows / 9.3% market | Yes |

## Deployment (Streamlit Community Cloud)

1. Push the repo to GitHub, including `hw08/` and the root `.streamlit/config.toml`.
2. On share.streamlit.io: **Create app** → repo `mis3060-bi-ai`, branch `main`, main file **`hw08/streamlit_app.py`**.
3. If the repo is private: open the app → **Share → Make this app public**. Test it in an incognito window.
4. Paste the URL at the top of this README and in Brightspace.

## Claude Code review findings

The full table is in `claude/ai_use_log.md`. Summary:

| # | Finding | Decision |
|---|---|---|
| 1 | Client Explorer used each client's own last month, so departed clients kept stale balances (2023: 162 clients, $358.7M) | **Fixed.** The list uses the year's last month; the 2024 list now ties to Ending Clients 2,325 and Ending AUM $12.73B |
| 2 | Advisor table showed `$-0.3M` (sign after `$`) | **Fixed.** `%+.1f` in a "$M" column |
| 3 | The AUM slider's range moved with the filters, so the saved value could fall out of range | **Fixed.** Fixed range |
| 4 | Saved advisor/client choice filtered out | **Fixed / verified.** Falls back to the largest |
| 5 | Filtering is not cached per combination | **Won't fix.** Fast enough (about 1 s) |
| 6 | Pages use `metrics._div` | **Won't fix.** Keeps one safe-divide rule |
| 7 | The fee-rate gap mixes price and client mix | **Won't fix; documented** on the page |

## Known limitations

- Synthetic data. Market Change is a residual (it includes fees and dividends), not a measured return.
- Client tier is the current tier, applied to all years. Region comes from the advisor on each fact row (same as the Power BI model).
- 3,875 suspect-return rows are excluded from alpha only, not from AUM.
- The fee-rate "gap vs firm" compares against the firm *under the current filters*, and part of it is client mix.
- Streamlit has no right-click drill-through. Tier drill-down is the sidebar filter.
- Community Cloud apps sleep when idle and take a few seconds to wake up.
