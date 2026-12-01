# HW7: Where Did 2024 Growth Come From? A Two-Page Wildcat Dashboard

**Student:** Aiden James Dumm · MIS3060 Business Intelligence with AI · Villanova University

> **Status:** Parts A–F are complete. `dashboard/hw07.pbix` is 22 MB, under GitHub's 100 MB limit. All 70 reconciled values match pandas, and all 32 extract sums match Power BI.

**Answer in one line:** AUM grew 19.6% in 2024 ($10.64B → $12.73B), and 96% of that came from market change. Net flows added only $77.5M (0.73% of opening AUM). Retail is the one tier where new money matters: net flows added 9.9 of its 19.1 points. Every region grew 19.3–20.5% with under 1 point from flows. See `executive_summary.md`.

## Structure

```
hw07/
├── README.md                  this file: how to run, script reviews, extract check, filter audit
├── design_plan.md             Part A, incl. Section 6 (the Claude-assisted formatting measure)
├── design/
│   ├── wireframe_page1_growth_drivers.png, wireframe_page2_segment_detail.png
│   ├── make_wireframes.py     draws the two wireframes
│   ├── make_prototypes.py     draws the three prototypes from the extract
│   └── prototypes/            option1_waterfall, option2_stacked_rate_bars, option3_clustered_dollars
│       └── claude_desktop/    the same prompt run in Claude Desktop: waterfall, stacked points, tier × region scatter
├── scripts/
│   ├── 00_make_extract.py     Part A: data/growth_extract.csv from the HW6 Clean CSVs
│   ├── 01_reconcile_kpis.py   Part D: pandas side, reconciliation, extract check
│   ├── 02_apply_model.ps1     Parts B–C: adds the measures, Bridge Step table and Client column to the open model
│   ├── 03_build_report.py     Parts B–C: writes both report pages into a copy of ICE12.pbix
│   └── 04_export_powerbi_values.ps1   Part D: Power BI side, reports/powerbi_values.csv
├── data/
│   ├── growth_extract.csv     75 rows: year × client tier × region
│   └── README.md              columns labeled balance or flow
├── dashboard/
│   ├── hw07.pbix              the report (Page 1 Growth Drivers, Page 2 Segment Detail, drill-through)
│   ├── page1.png, page2.png   screenshots with slicer and filter state (Page 2 after drilling through on UHNW)
│   ├── export_queries.dax     the DAX queries behind powerbi_values.csv (paste into DAX query view)
│   └── model/measures.json    every HW7 measure, the Bridge Step table and the Client column
├── reports/
│   ├── powerbi_values.csv     70 values read from hw07.pbix (measure, slice, value), as in HW6
│   ├── kpi_reconciliation.csv Power BI vs pandas, HW6 columns and tolerances
│   └── extract_check.csv      2024 extract summed to tier and region vs the Power BI values
├── claude/
│   ├── design_critique.md     Part E: round 1 (9 suggestions) + round 2 in Claude Desktop (11 suggestions), a wrong claim in each round, before/after
│   └── before.png, after.png (+ before_page1.png, after_page1.png, after_round2.png)
└── executive_summary.md       Part F: 184-word summary + audit table
```

## How to run

From the repository root (`mis3060-bi-ai/`), with the packages in `requirements.txt`.

**Part A**, the extract and design images:

```bash
python hw07/scripts/00_make_extract.py
```

```bash
python hw07/design/make_wireframes.py hw07/design
```

```bash
python hw07/design/make_prototypes.py
```

**Parts B–C.** `hw07/dashboard/hw07.pbix` is already built. To rebuild it from ICE12:

1. Generate the pages into a copy of ICE12 (the data model is not touched):

```bash
python hw07/scripts/03_build_report.py path/to/ICE12.pbix path/to/hw07_build.pbix
```

2. Open the new file in Power BI Desktop. Its visuals show errors until the measures exist.
3. Add the model objects to the open file:

```bash
powershell -ExecutionPolicy Bypass -File hw07/scripts/02_apply_model.ps1
```

4. In Power BI, use **File → Save as** `hw07/dashboard/hw07.pbix`.

**Part D**, with `hw07.pbix` open in Power BI Desktop as the last file opened:

```bash
powershell -ExecutionPolicy Bypass -File hw07/scripts/04_export_powerbi_values.ps1
```

```bash
python hw07/scripts/01_reconcile_kpis.py
```

Last run: `70 rows reconciled · match: 70, mismatch: 0, required rows missing: 0 · extract check: 32 of 32 tier/region sums match`. The script exits with code 1 on any mismatch or missing row. A test with one value changed by $0.02 (Market Change, 2024 Retail) was caught as a mismatch and exited with 1.

**About how this was built:** both Python scripts, the report pages and the measures were drafted and reviewed with Claude in **Claude Code** (findings below). The prototype prompt (design plan Section 5) and a second design critique (`claude/design_critique.md`, round 2) were also run in **Claude Desktop**, and its suggestions drove the final round of changes. The executive summary was drafted by Claude from the verified values and rewritten in my own words.

## Claude Code review: `scripts/00_make_extract.py`

| # | Finding | Change |
|---|---|---|
| 1 | The first draft filled missing `net_flows` with 0. In Power BI, `[Net Flows]` returns **BLANK** for a group with no deposits or withdrawals, not 0, so a filled 0 would make the extract and the model disagree on an empty group. | Removed the fill. Blank stays blank. (No group is actually empty: all 75 rows have flows.) |
| 2 | The firm-total checks ran **after** rounding to cents. With 15 groups per year, rounding alone could drift up to ±$0.075 and trip the $0.05 tolerance for the wrong reason. | The checks now run on unrounded values. Rounding happens only just before writing the CSV. |
| 3 | The assignment says "December snapshot", but `[Ending AUM]` uses `LASTNONBLANK`, which is **each group's own last snapshot** in the year. They agree only if every tier × region group has a December row. | Added a guard that stops the script if any group's last snapshot in a year isn't December. It passes. |
| 4 | Region could come from `dim_client[advisor_id]` or from the fact row's `advisor_id`. The Power BI model uses the **fact row** (`fact_portfolio_snapshot[advisor_id]` and `fact_transactions[advisor_id]` → `dim_advisor`). | Joined through the fact rows, as the model does. Checked that the two paths agree on every row (0 differences), so the choice doesn't change any number. |
| 5 | Orphan keys would drop rows silently in an inner join. | Added a check that every snapshot and transaction row has a matching client and advisor (0 orphans). Also checked that no snapshot or transaction date falls outside `dim_date`. |

Checked and left as is: the 516 deposits and withdrawals flagged `is_post_departure_txn` are kept, because `[Net Flows]` keeps them. 2020 has no prior year, so `ending_aum_ly` and `market_change` are blank for its 15 rows (and the rows are kept).

## Claude Code review: `scripts/01_reconcile_kpis.py`

The script extends the HW6 reconciliation. It keeps the same filter-context approach, columns and tolerances, and adds a region filter, `[Market Change]`, `[Market Change Rate]` and the extract check.

| # | Finding | Change |
|---|---|---|
| 1 | **The assignment's `[Market Change]` is wrong for a year with no prior year.** DAX treats a blank `[Ending AUM LY]` as 0, so 2020 shows about $8B of "market change": the whole opening book. The pandas twin copied that behavior faithfully, so both sides "matched" on a meaningless number. | Changed the **measure** to `IF ( NOT ISBLANK ( [Ending AUM LY] ), … )` and the pandas twin to match. 2021–2024 values are unchanged, and 2020 is now blank, consistent with the extract. Documented in `design_plan.md` (Section 4). |
| 2 | The extract check compared the extract with the **pandas** column of the reconciliation. The assignment asks whether the extract matches the dashboard. | It now compares with `powerbi_value`. The extract is pandas too, so checking it against pandas would only prove pandas agrees with itself. |
| 3 | Region has to filter the **fact row's** `advisor_id` (how the model joins `dim_advisor`), not the client's advisor. | Implemented as an advisor-id filter on each fact table. The extract script showed that both paths give the same rows, and the 2024 region rows reconcile to the cent. |
| 4 | Without a tamper test, a reconciliation that always prints "match" proves nothing. | Ran it on a copy of `powerbi_values.csv` with Market Change · 2024 \| Retail changed by $0.02. It reported `MISMATCH` and exited with 1. |
| 5 | Output paths: a test run on another `powerbi_values` file must not overwrite the submitted reports. | As in HW6, a run with a file argument writes its reconciliation and extract check next to that file. |

**Rows reconciled (2024):** the Page 1 cards at firm level (Ending AUM, AUM YoY %, Net Flows, Market Change, Organic Growth Rate) plus Ending AUM LY and Market Change Rate; the same 7 measures for each tier (3) and each region (5); and the Page 2 cards for **UHNW** (Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha, Alpha Signal, Top 10 Client Share). That's 7 + 21 + 35 + 7 = **70 rows, all matching**. The largest currency difference is under $0.00001 (floating-point noise on a $12.7B sum), and the ratio differences round to 0 at 10 decimals.

## Extract check (Part D.3)

`reports/extract_check.csv` sums the 2024 rows of `data/growth_extract.csv` to each tier (3) and each region (5) for Ending AUM, Ending AUM LY, Net Flows and Market Change. It compares each sum with the **Power BI** value in the matching `kpi_reconciliation.csv` row.

**Result: 32 of 32 match** within $0.01. The extract (built in pandas without Power BI) and the dashboard agree on every tier and region number in the growth split, so the prototypes in `design/prototypes/` and the dashboard describe the same data.

## Filter audit (Part D.4)

Checked in Power BI Desktop on the saved `hw07.pbix` (Filters pane and the Visualizations drill-through well; both are visible in `dashboard/page1.png` and `page2.png`).

**Report level (all pages):** no filters.

**Page 1: Growth Drivers**

| Item | Setting | Can it change a number silently? |
|---|---|---|
| Page-level filters | None | n/a |
| Year slicer | `dim_date[year]` = **2024**, single select, saved | No. It's shown on the page as a dropdown, and every card subtitle and title repeats the year. |
| Year slicer, visual-level filter | `year is not blank` (on the slicer only) | No. It only hides the blank member that the inactive `dim_client[client_since] → dim_date` relationship creates (clients who joined before 2020). A query against the model found **0** fact rows with a missing date, client or advisor, so the blank member carries no numbers. |
| Risk-profile slicer | `dim_client[risk_profile]` = All (no selection) | No. All six profiles are included, and the 70 reconciled values were exported in this state. |
| Visual-level filters on the cards, waterfall, tier and region charts | None | n/a |
| Edited interactions | **None.** Defaults apply: clicking a tier or region bar cross-filters the cards and waterfall and cross-highlights the other bar chart. | No. The filter is visible as the selection, and clearing it restores the totals. |
| `Bridge Step` (waterfall axis) | Disconnected table, no relationships | No. It only orders the three steps. Each value comes from `[Ending AUM LY]`, `[Net Flows]` or `[Market Change]` under the page's filters, and the waterfall's Total equals Ending AUM ($12.73bn). |

**Page 2: Segment Detail (drill-through, hidden in view mode)**

| Item | Setting | Can it change a number silently? |
|---|---|---|
| Drill-through filter | `dim_client[client_tier]` = the tier right-clicked (UHNW in `page2.png`) | No. It's shown in the drill-through well and repeated in the subtitle "UHNW clients \| 2024". |
| Keep all filters | **On.** The year (2024) and the risk profile carry over from Page 1. | No. The carried-over `year is 2024` shows in the well, and the subtitle names the year. The UHNW cards ($9.65bn, 244, $39.54M, 36.14 bps, +1.41%) equal the reconciled `Page 2 \| 2024 \| UHNW` rows. |
| Top-10 table, visual-level filter | `dim_client[Client]`: **Top N 10 by `[Ending AUM]`** | No, by design. It limits the table to 10 rows and affects no card. **Checked:** the table's title and alt text quote the tier's top-10 share, and they would silently read 100% inside this filter. Both use `CALCULATE ( [Top 10 Client Share], REMOVEFILTERS ( dim_client[Client] ) )`, and both show 8.1% for UHNW, matching the reconciled row. |
| Tier waterfall (added in round 2) | No visual-level filters; uses the drill-through tier and the carried-over year | No. For UHNW 2024 it shows $8,067.0M + $8.1M + $1,572.5M = $9,647.6M, matching the reconciled UHNW Ending AUM LY, Net Flows, Market Change and Ending AUM. |
| Other visual-level filters | None | n/a |
| Edited interactions | None | n/a |
| Back button | Action = Back (returns to Growth Drivers; tested with Ctrl+click in Desktop) | n/a |

**Conclusion:** no filter on either page changes a number without being visible to the reader. The only hidden filter is `year is not blank` on the slicer, and it excludes no data.

## Notes and limitations

- **Market Change is a residual**, not a measured return: performance plus fees debited, dividends and other cash effects. This is stated on Page 1, in `data/README.md` and in the summary.
- **`client_tier` is the client's current tier**, applied to every year.
- **The waterfall colors bars by sign only.** The prior-year bar shares the "increase" blue, and Power BI won't rename the Total bar. See critique row 7.
- **Development note:** `dashboard/model/measures.json` and `scripts/03_build_report.py` define everything in the report except the base model, so the file can be rebuilt from ICE12 and reviewed as text.
