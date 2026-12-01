# Part E: Design Critique with Claude

**Audience:** Wildcat Capital's managing director (strategic).
**Question:** "Where did 2024 growth come from, markets or new money, and which client segments and regions drove it?"
**How the critique was run:** Claude was given a screenshot of each page from the first build of `hw07.pbix`, together with the audience, the question and the filter state (year = 2024, risk profile = all; Page 2 opened directly, so it showed all tiers and all years). It critiqued each page against the Week 11 checklist: chart choice, preattentive focus, clutter, axes, color and accessibility, layout, and titles. Every claim was checked against the measures and the data before deciding. The critique was run with Claude in Claude Code, the same session that built the report, not in Claude Desktop.

**Prompt (based on slide 35):**

> This Power BI page is for Wildcat's managing director, who needs to see whether 2024 growth came from markets or new money. Filters: year = 2024, risk profile = all. Critique it against the Week 11 checklist (chart choice, preattentive focus, clutter, axes, color and accessibility, layout, titles). List the top 3 changes in priority order, and suggest alternatives, not just faults.

## Claude's top three changes (in priority order)

1. **Page 2 trend axis:** dates are drawn as text categories (every 1st of the month spelled out), so the x-axis is unreadable and needs a scroll bar.
2. **Page 1 year slicer:** it lists a "(Blank)" year and is scrolled so that the saved 2024 selection can't be seen. The reader can't tell which year the page shows.
3. **Page 2 data bars:** dark blue bars sit under the AUM values and hide the numbers.

## Suggestions log

| # | Page | Claude's suggestion | Week 11 principle | Check against the data/report | Decision | Reason / what changed |
|---|---|---|---|---|---|---|
| 1 | 2 | Make the trend's x-axis continuous (months), not one text label per date. | Comparison over time → a readable time axis | True: the category axis was categorical. | **Accept** | `categoryAxis.axisType` set to continuous. The axis now reads Jan 2024 … Nov 2024. |
| 2 | 1 | Replace the year list with a dropdown that shows the selection, and hide "(Blank)". | Context on every page; filter state must be visible | True: `(Blank)` came from the inactive `client_since → dim_date` relationship (clients who joined before 2020 add a blank member). No fact row is missing a date, so hiding it changes no number. | **Accept** | Dropdown, saved = 2024, plus a visual-level filter "year is not blank" on the slicer only. |
| 3 | 2 | Lighten the data bars so the AUM values stay readable. | Decluttering; the data must stay legible | True. | **Accept** | Bar color changed to light blue `#A9CCE8`. |
| 4 | 1 | The Net flows card reads "77.51M" with no $ sign, unlike the other currency cards. | Consistent units | True: the ICE12 `[Net Flows]` measure had no currency format string. | **Accept** | Gave `[Net Flows]` the same `\$#,0.00` format as the other dollar measures. Now "$77.51M". |
| 5 | 1 | Align the waterfall with the tier chart; a gap under the slicers wastes space top-left. | Layout: Z-pattern, aligned grid | True. | **Accept** | Slicers made compact (dropdowns), and the waterfall now starts at the same height as the tier chart. |
| 6 | 1 | The region chart's orange labels overflow their thin segments (0.5–0.8% of a 20% bar) and can't be read. | Decluttering | True. | **Adapt** | Hid the labels on the net-flows segment of the region chart only. The values stay in the dynamic title ("net flows added at most 0.8%"), the tooltip and the alt text, and the subtitle says to hover. The tier chart keeps both labels because its Retail flows segment is wide. |
| 7 | 1 | Color the waterfall's start bar grey (like the end total), and rename "Total" to "Dec 2024 AUM". | One accent; insight-first labels | True as a fault. | **Reject** | The Power BI waterfall colors bars only by sign (increase / decrease / total) and can't rename the automatic Total bar. Faking it with a different visual would lose the bridge logic that slide 17 recommends. The subtitle states "= Dec AUM (Total)" instead. |
| 8 | 2 | The back button is a large blue block with only a small icon. | Decluttering; consistent style | True. | **Adapt** | White fill with a grey outline and the same small size. The first attempt at this change didn't apply because the fill property was wrong, and it was fixed in the second build. |
| 9 | 2 | Put "bps" in the Fee Yield card's value, not only in its title. | Readable units | True, but minor. | **Reject** | The title already says "Fee yield (bps)". Writing the unit into the value would need a text measure, and the card would lose its number formatting. |

## A claim Claude made about the page that was wrong

**Claude said the top-10 table color-codes alpha: "alpha in blue when ahead of benchmark, orange when behind".** Claude wrote this into the table's subtitle when it designed the page, and it repeated it in its first read of the screenshot. Zooming into the screenshot showed every alpha value in the same grey, including Tracy Smith's **-0.71%**. The rule was in the report file, but under a property name Power BI doesn't recognize (`fontColorPrimary` instead of `fontColor`), so Power BI ignored it without an error. Fixed in the second build, where -0.71% now shows in orange and the positive values in blue. **Lesson:** Claude describes what it intended to build, so every claim about a page has to be checked against the rendered page.

## Before / after

**Page 2: the change accepted in rows 1 and 3** (continuous trend axis, readable data bars; also row 8, the back button).

| Before | After |
|---|---|
| ![Before](before.png) | ![After](after.png) |

*The before shot was taken with Page 2 opened directly (all tiers, all years). The after shot is the real drill-through from the UHNW bar with Keep all filters on (UHNW, 2024), which is the state the page is used in.*

**Page 1: the change accepted in rows 2, 4 and 5** (year dropdown without "(Blank)", "$" on Net flows, aligned layout).

| Before | After |
|---|---|
| ![Before, Page 1](before_page1.png) | ![After, Page 1](after_page1.png) |
