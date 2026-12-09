# AI Use Log: HW8

**Tools:** Claude Code (Claude Desktop app, Code tab) built and reviewed the app. All numbers were checked by `pytest` against the Assignment 6/7 verified values, by Streamlit `AppTest` runs of every page under several filter combinations, and by reading full-page screenshots.

> **Note on how this log was produced:** the entries below record one Claude Code session. I gave the opening request (Entry 1); Claude then worked through the assignment in steps, and each later entry is one of those steps, with the instruction it worked from. The errors listed are real ones from that session, each caught by a test or check, not by trusting the output.

## Entry 1: Build the data layer and metrics module

- **Prompt (Claude Code):** *"Please read the new HW08 assignment in the business intelligence folder and begin completing."* Context Claude used: the HW08 brief, my HW6 `measure_reconciliation.csv`, my HW7 `kpi_reconciliation.csv` and `measures.json` (the DAX definitions), and the six Clean CSVs.
- **What I used:** `wildcat/data.py` (`load_tables`, `build_monthly`, `client_snapshots`) and `wildcat/metrics.py`. The ICE 13 files were not on this computer, so the module was rebuilt from the HW6/HW7 DAX definitions, the same measures behind the Power BI report.
- **What I changed:** the first draft of `_last()` picked the last month by `aum > 0`. Changed to `clients > 0`, which mirrors DAX `LASTNONBLANK(…, COUNTROWS(fact_portfolio_snapshot))`: a month counts if it has snapshot rows, not if the balance is positive.
- **Check:** a smoke run printed 2024 Ending AUM $12,729,572,078.86, Fees $48,714,005.93, Net Flows $77,513,055.26, Effective Fee Rate 45.5323 bps and Market Change $2,007,087,286.60. All match HW6/HW7 to the cent.

## Entry 2: Write the pytest suite

- **Instruction:** at least five tests on `metrics.py` with values from my Assignment 6 verification, including a trap test and a first-year test.
- **What I used:** `tests/test_metrics.py`, 10 test functions (13 cases): firm KPIs, growth split, each tier, Northeast, UHNW Page 2 cards, **two trap tests** (Ending AUM ≠ sum of monthly AUM; alpha excludes suspect returns), the first year, `money()` formatting, and empty slices.
- **What I changed:** nothing in the expected values. Each is copied from a reconciled row, not from the code under test, so a test can't pass just because the code agrees with itself.
- **Result:** `13 passed`.

## Entry 3: Build the pages, then test every page under several filter combinations

- **Instruction:** build Growth Overview, Advisor Explorer, Client Explorer and About with shared sidebar filters and empty states, then run every page for 2024, 2020, 2022, no tier selected and Retail + West.
- **What I used:** the four pages, `streamlit_app.py` and `wildcat/ui.py`.
- **Errors Claude made that the checks caught:**
  1. **The advisor flag flagged nobody.** The first threshold was ±5 bps. The AppTest output read *"0 of 25 advisors price more than 5 bps below the firm"*. Printing the gaps showed 2024 runs from −3.4 to +8.2 bps, so the flag was useless. Changed it to ±2 bps: 2 advisors below, 6 above.
  2. **A wrong headline.** For Retail + West the overview said *"Markets drove 46% of 2024 AUM growth; net flows added only $3.2M"*. In that segment, flows were the larger part. Added a branch: *"New money drove 54%…"*.
- **What I kept:** no page raised an exception. With no tier selected, every data page shows `st.warning` and stops. 2020 shows *"first year…"* with n/a cards, and 2022 shows *"Markets cut AUM by $777.72M"* (matches HW7's −$0.78B).

## Entry 4: Screenshot review (the visual check)

- **Instruction:** screenshot every page with the 2024 defaults and read them as the managing director would.
- **Errors caught:**
  1. **`$-0.3M` in the advisor scorecard.** Susan Rogers' 2024 net flows were negative. The `st.column_config` format `"$%.1fM"` put the minus after the dollar sign. This is the exact bug the brief warns about for `money()`, and the pytest suite couldn't catch it because it was in the table format, not in `metrics.py`. Changed the column to `Net flows ($M)` with format `%+.1f` (shows `-0.3`).
  2. **Clipped total labels** on the tier and region bars (`+19…`). Set the x-axis range with headroom.
  3. **Truncated tables** on About: the KPI definitions and audit tables hid their last rows. Set each table's height to fit all its rows.

## Entry 5: Audited summary for the managing director

- **Prompt:** the verified 2024 values (Ending AUM, LY, YoY, Net Flows, Market Change, Organic Growth, tier and region splits, Total Fees, Effective Fee Rate), pasted as numbers. Asked for a 120–150-word summary that answers *"where did growth come from"* and states a limitation.
- **What I used / changed:** Claude's draft (126 words) kept the structure of my HW7 summary. I rewrote it in my own words (plainer wording, spelled-out units, split into four short paragraphs). My first rewrite was 181 words, over the 150-word limit, and said *"Rising markets added $2.01 billion"*, which contradicts my own caveat that Market Change also includes fees and dividends. Claude flagged both. I cut it to **148 words** and changed the phrase to *"Market change added $2.01 billion"*. All 14 numbers are unchanged.
- **Audit:** the About page shows each number, the `metrics.py` function behind it (recomputed live), and the test or reconciliation row that checks it. All 14 numbers match.

## Claude Code review of the whole `hw08/` folder (Part F.2)

Scope: balances vs. flows, caching, empty states, deployment readiness.

| # | Finding | Decision |
|---|---|---|
| 1 | **Client Explorer used each client's *own* last month in the year** as "year-end AUM". A client who left mid-year kept a stale balance (the HW6 Top-10 trap again). Checked: no effect in 2024, but in **2023 it listed 162 departed clients with $358.7M of stale AUM**. | **Fixed.** The list now uses the year's last month. With suspect returns included, the 2024 list totals 2,325 clients and $12.73B, equal to Ending Clients and Ending AUM. |
| 2 | **The AUM slider's range depended on the filters.** Its max came from the filtered list, so changing the year or tier changed the widget's bounds, and the saved `key="ce_aum"` value could fall outside them. | **Fixed.** The range is fixed from all clients and years. |
| 3 | **Saved drill-down choices can be filtered out** (an advisor or client who is no longer in the list after a sidebar change). | **Fixed / verified.** The pages fall back to the largest advisor/client. An AppTest picked Jeffrey Lawrence, then filtered Region = West: no exception, Melanie Munoz shown. |
| 4 | **Caching:** `load_app_data()` is `@st.cache_data`. The filtering in `streamlit_app.py` runs on each rerun, but it only filters the 4,500-row monthly table and the client table (fast). | **Won't fix.** Caching per filter combination would add memory for no visible gain (a full page loads in about 1 s locally). |
| 5 | **Pages call `metrics._div`**, a private helper, for derived shares. | **Won't fix.** It's the same safe-divide rule the KPIs use (NaN on zero). Duplicating it in the pages would risk two definitions. |
| 6 | **Deployment:** paths are built from `__file__` (`Path(__file__).resolve().parent.parent / "data" / "wildcat"`). `requirements.txt` lists streamlit, pandas, plotly and numpy (everything the app imports). The CSVs are un-ignored in the repo's `.gitignore` (`!hw08/**/*.csv`), and the theme is copied to the repo root `.streamlit/config.toml`. | **No change needed.** |
| 7 | **The fee-rate gap mixes price and mix:** UHNW-heavy books pay lower rates. | **Won't fix in the metric; documented.** A caption on the page tells the reader to filter to one tier to compare like with like. |
