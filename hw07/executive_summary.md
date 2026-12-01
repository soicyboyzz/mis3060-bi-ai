# Executive Summary: Where Did 2024 Growth Come From?

**To:** Managing Director, Wildcat Capital · **Re:** 2024 AUM growth · **Source:** `dashboard/hw07.pbix`, every number reconciled in `reports/kpi_reconciliation.csv`

The short answer is that our AUM growth in 2024 came from markets, not new money. We went from $10.64B to $12.73B, up 19.6%, but net flows only brought in $77.5M, or 0.73% of opening AUM. Market change did the heavy lifting at $2.01B, about 96% of the increase.

When I broke it down, the same story showed up almost everywhere. UHNW clients hold about three-quarters of our AUM and grew 19.6%, yet flows added just 0.1 points. HNW also grew 19.6%, with 1.2 points from flows. Retail was the one bright spot for new money: it grew 19.1%, and 9.9 points of that came from flows. That $44.2M is 57% of the firm’s net flows, from our smallest book. Regionally, growth ran from 19.3% in the Southeast to 20.5% in the Midwest, and flows added under 1 point in every region.

What worries me: this growth depends on markets, and in 2022 market change cut AUM by $0.78B. One caveat: Market Change is a leftover (a residual). It’s whatever flows don’t explain, so it includes fees, dividends and data gaps, not just investment returns. I also applied today’s client tiers to every year.

*(194 words.)*

---

## Audit table

Every number and claim in the summary, the measure behind it, and the reconciliation row that supports it. The `kpi_reconciliation.csv` rows compare the Power BI value with an independent pandas calculation, with the HW6 tolerance: $0.01 for currency, 0.0001 for ratios.

| # | Claim in the summary | Value in Power BI (unrounded) | Measure | Supporting row(s) in `kpi_reconciliation.csv` | Status |
|---|---|---|---|---|---|
| 1 | AUM grew **19.6%** in 2024 | 0.195830 | `[AUM YoY %]` | AUM YoY % · Year 2024 | Correct |
| 2 | from **$10.64B** | 10,644,971,737.00 | `[Ending AUM LY]` | Ending AUM LY · Year 2024 | Correct |
| 3 | to **$12.73B** | 12,729,572,078.86 | `[Ending AUM]` | Ending AUM · Year 2024 | Correct |
| 4 | Net flows added **$77.5M** | 77,513,055.26 | `[Net Flows]` | Net Flows · Year 2024 | Correct |
| 5 | **0.73%** of opening AUM | 0.007282 | `[Organic Growth Rate]` | Organic Growth Rate · Year 2024 | Correct |
| 6 | Market change added **$2.01B** | 2,007,087,286.60 | `[Market Change]` | Market Change · Year 2024 | Correct |
| 7 | **About 96%** of the increase | 2,007,087,286.60 ÷ (12,729,572,078.86 − 10,644,971,737.00) = 0.963 | `[Market Share of Growth]` (also the Page 1 waterfall title) | Market Change, Ending AUM, Ending AUM LY · Year 2024 | Correct (derived from three reconciled rows) |
| 8 | UHNW holds **about three-quarters** of AUM | 9,647,598,426.64 ÷ 12,729,572,078.86 = 0.758 | `[Ending AUM]` | Ending AUM · 2024 \| UHNW and · Year 2024 | Correct (derived) |
| 9 | UHNW grew **19.6%** | 0.195931 | `[AUM YoY %]` | AUM YoY % · 2024 \| UHNW | Correct |
| 10 | UHNW: net flows **0.1 points** | 0.001004 | `[Organic Growth Rate]` | Organic Growth Rate · 2024 \| UHNW | Correct |
| 11 | HNW grew **19.6%**, **1.2 points** from flows | 0.196402 / 0.011843 | `[AUM YoY %]`, `[Organic Growth Rate]` | AUM YoY % and Organic Growth Rate · 2024 \| HNW | Correct |
| 12 | Retail grew **19.1%** | 0.191286 | `[AUM YoY %]` | AUM YoY % · 2024 \| Retail | Correct |
| 13 | Retail: **9.9 points** from net flows | 0.098670 | `[Organic Growth Rate]` | Organic Growth Rate · 2024 \| Retail | Correct |
| 14 | Retail net new money **$44.2M** | 44,184,047.61 | `[Net Flows]` | Net Flows · 2024 \| Retail | Correct |
| 15 | **57%** of the firm's net new money | 44,184,047.61 ÷ 77,513,055.26 = 0.570 | `[Net Flows]` | Net Flows · 2024 \| Retail and · Year 2024 | Correct (derived) |
| 16 | "from the smallest book" | Retail Ending AUM LY $447.8M vs HNW $2,130.2M, UHNW $8,067.0M | `[Ending AUM LY]` | Ending AUM LY · 2024 \| each tier | Correct |
| 17 | Region growth **19.3% (Southeast)** to **20.5% (Midwest)** | 0.193133 / 0.204717 | `[AUM YoY %]` | AUM YoY % · 2024 \| Southeast and 2024 \| Midwest (the min and max of the five regions) | Correct |
| 18 | Net flows **under 1 point** in every region | highest 0.008484 (Northeast) | `[Organic Growth Rate]` | Organic Growth Rate · 2024 \| each of the five regions | Correct |
| 19 | 2022: market change **cut AUM by $0.78B** | −777,716,973.41 (sum of the 15 rows for 2022 in the extract) | `[Market Change]` (Page 1 title shows "Markets cut AUM by $0.78B in 2022" when the slicer is set to 2022) | Not a 2024 row: from `data/growth_extract.csv` (year 2022, `market_change` summed over tiers and regions). The extract matches Power BI to the cent on every 2024 tier and region row (`reports/extract_check.csv`). | Correct (extract, not in the 2024 reconciliation) |
| 20 | **Limitation:** Market Change is a residual, not a measured return; it absorbs fees, dividends and data gaps | definition of `[Market Change]` | `[Market Change]` | Caveat text box on Page 1; `data/README.md` | Stated |
| 21 | **Limitation:** tiers are today's tiers applied to every year | `dim_client[client_tier]` is a current attribute | n/a | `data/README.md` (Notes) | Stated |

**How this summary was written:** Claude was given the verified 2024 values from `reports/powerbi_values.csv` as text (not a screenshot) and asked for a 150–200-word summary that answers the business question and states a limitation. I then rewrote the draft in my own words, kept every figure, and checked each one against the reconciliation rows above.

**Not covered by the reconciliation:** the 2022 figure (row 19) comes from the extract, not from a Power BI card. It is labeled that way above.
