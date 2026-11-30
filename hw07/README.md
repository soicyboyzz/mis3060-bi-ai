# HW7: Where Did 2024 Growth Come From? A Two-Page Wildcat Dashboard

**Student:** Aiden James Dumm · MIS3060 Business Intelligence with AI · Villanova University

> **Status:** Part A is complete: extract, data README, wireframes, prototypes, and design plan Sections 1–5. Design plan Section 6 (the formatting measure) is added after Page 1 is built. Parts B–F are next.

## Structure

```
hw07/
├── README.md                  this file: how to run, script reviews, extract check, filter audit
├── design_plan.md             Part A (audience, wireframes, visual choices, interactions, prototypes, formatting measure)
├── design/
│   ├── wireframe_page1_growth_drivers.png
│   ├── wireframe_page2_segment_detail.png
│   ├── make_wireframes.py     draws the two wireframes
│   ├── make_prototypes.py     draws the three prototypes from the extract
│   └── prototypes/            option1_waterfall, option2_stacked_rate_bars, option3_clustered_dollars
├── scripts/
│   ├── 00_make_extract.py     builds data/growth_extract.csv from the HW6 Clean CSVs
│   └── 01_reconcile_kpis.py   (Part D)
├── data/
│   ├── growth_extract.csv     75 rows: year × client tier × region
│   └── README.md              columns labeled balance or flow
├── dashboard/                 (Parts B–C) hw07.pbix, page1.png, page2.png
├── reports/                   (Part D) powerbi_values.csv, kpi_reconciliation.csv
├── claude/                    (Part E) design_critique.md, before.png, after.png
└── executive_summary.md       (Part F)
```

## How to run

From the repository root (`mis3060-bi-ai/`), with the packages in `requirements.txt`:

```bash
python hw07/scripts/00_make_extract.py
```

```bash
python hw07/design/make_wireframes.py hw07/design
```

```bash
python hw07/design/make_prototypes.py
```

`00_make_extract.py` reads `hw06/data/*.csv` (the same files the HW6 reconciliation reads), writes `hw07/data/growth_extract.csv`, and prints the 2024 firm totals. It stops with an error if any of its checks fail.

## Claude Code review: `scripts/00_make_extract.py`

What the review flagged, and what changed:

| # | Finding | Change |
|---|---|---|
| 1 | The first draft filled missing `net_flows` with 0. In Power BI, `[Net Flows]` returns **BLANK** for a group with no deposits or withdrawals, not 0, so a filled 0 would make the extract and the model disagree on an empty group. | Removed the fill. Blank stays blank. (No group is actually empty: all 75 rows have flows.) |
| 2 | The firm-total checks ran **after** rounding to cents. With 15 groups per year, rounding alone could drift up to ±$0.075 and trip the $0.05 tolerance for the wrong reason. | The checks now run on unrounded values. Rounding happens only just before writing the CSV. |
| 3 | The assignment says "December snapshot", but `[Ending AUM]` uses `LASTNONBLANK`, which is **each group's own last snapshot** in the year. They agree only if every tier × region group has a December row. | Added a guard that stops the script if any group's last snapshot in a year isn't December. It passes. |
| 4 | Region could come from `dim_client[advisor_id]` or from the fact row's `advisor_id`. The Power BI model uses the **fact row** (`fact_portfolio_snapshot[advisor_id]` and `fact_transactions[advisor_id]` → `dim_advisor`). | Joined through the fact rows, as the model does. Checked that the two paths agree on every row (0 differences), so the choice doesn't change any number. |
| 5 | Orphan keys would drop rows silently in an inner join. | Added a check that every snapshot and transaction row has a matching client and advisor (0 orphans). Also checked that no snapshot or transaction date falls outside `dim_date`. |

Checked and left as is: the 516 deposits and withdrawals flagged `is_post_departure_txn` are kept, because `[Net Flows]` keeps them. 2020 has no prior year, so `ending_aum_ly` and `market_change` are blank for its 15 rows (and the rows are kept).

**Check against HW6:** the 2024 totals in the extract match the Power BI values in `hw06/reports/powerbi_values.csv` to the cent:
- **Firm:** Ending AUM, Ending AUM LY and Net Flows
- **Each tier (HNW, Retail, UHNW):** the same three measures

## Extract check (Part D.3)

*(To do after `01_reconcile_kpis.py`.)*

## Filter audit (Part D.4)

*(To do after building the pages.)*
