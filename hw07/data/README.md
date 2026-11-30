# `growth_extract.csv`

A small aggregated extract for prototyping the "markets vs. new money" split in Claude Desktop. It's built by `scripts/00_make_extract.py` with pandas from the same Clean CSVs that the HW6 reconciliation reads (`hw06/data/`), not from Power BI.

**Grain:** one row per **year × client tier × region**. That's 5 years (2020–2024) × 3 tiers (HNW, Retail, UHNW) × 5 regions (Mid-Atlantic, Midwest, Northeast, Southeast, West) = **75 rows**.

## Columns

| Column | Type | Balance or flow | Definition | Power BI equivalent |
|---|---|---|---|---|
| `year` | interval (time) | — | Calendar year | `dim_date[year]` |
| `client_tier` | ordinal | — | Retail < HNW < UHNW | `dim_client[client_tier]` |
| `region` | nominal | — | Region of the advisor on the fact row | `dim_advisor[region]` |
| `ending_aum` | ratio, $ | **Balance** | Sum of `aum` on the December snapshot of the year (dated YYYY-12-01) | `[Ending AUM]` |
| `ending_aum_ly` | ratio, $ | **Balance** | The same tier × region's `ending_aum` one year earlier. Blank for 2020. | `[Ending AUM LY]` |
| `net_flows` | ratio, $ | **Flow** | Deposits − withdrawals, summed over the calendar year | `[Net Flows]` |
| `market_change` | ratio, $ | **Flow** (a change over the year) | `ending_aum − ending_aum_ly − net_flows`. Blank for 2020. | `[Market Change]` |

## How to add them up

- **Balances** (`ending_aum`, `ending_aum_ly`) are point-in-time snapshots. You **can** add them across tiers or regions *within one year*, because those are different clients on the same date. You **cannot** add them across years: 2023 + 2024 Ending AUM counts the same money twice and describes no real date.
- **Flows** (`net_flows`, `market_change`) happen over a year. You can add them across tiers, regions *and* years. For example, 2021–2024 market change summed is the total market change over four years.
- **Ratios** are not columns here. Recompute them from the sums, never average them: organic growth = Σ `net_flows` ÷ Σ `ending_aum_ly`, and YoY % = (Σ `ending_aum` − Σ `ending_aum_ly`) ÷ Σ `ending_aum_ly`.

## Notes and caveats

- **Market change is a residual, not a measured return.** It is everything in the year's AUM change that net flows don't explain. That's mostly investment performance, but it also includes fees debited from accounts, dividends, and any data gaps.
- **Region comes from the fact row's `advisor_id`**, which is how the Power BI model joins every fact table to `dim_advisor`. In this data the fact-row advisor always equals the client's advisor in `dim_client`, so joining either way gives the same numbers.
- **`client_tier` is a current attribute.** A client who moved up a tier is counted in their current tier for every year.
- **Net flows include 516 deposits and withdrawals flagged `is_post_departure_txn = 1`.** The `[Net Flows]` measure keeps them too, so the extract matches Power BI.
- **Check totals (2024, firm):** `ending_aum` $12,729,572,078.86 · `ending_aum_ly` $10,644,971,737 · `net_flows` $77,513,055.26 · `market_change` $2,007,087,286.60. The script asserts that each year's groups add up to the firm totals.
