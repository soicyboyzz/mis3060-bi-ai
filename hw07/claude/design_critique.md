# Part E: Design Critique with Claude

**Audience:** Wildcat Capital's managing director (strategic).
**Question:** "Where did 2024 growth come from, markets or new money, and which client segments and regions drove it?"
**How the critique was run:** Claude was given a screenshot of each page from the first build of `hw07.pbix`, together with the audience, the question and the filter state (year = 2024, risk profile = all; Page 2 opened directly, so it showed all tiers and all years). It critiqued each page against the Week 11 checklist: chart choice, preattentive focus, clutter, axes, color and accessibility, layout, and titles. Every claim was checked against the measures and the data before deciding. Round 1 was run with Claude in Claude Code, the same session that built the report. Round 2, at the end of this file, was run in **Claude Desktop** on the round-1 result.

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

---

# Round 2: critique in Claude Desktop

After the round-1 changes, I gave **Claude Desktop** `dashboard/page1.png` and `page2.png` with the audience, the question and the filter state (Page 1: year 2024, risk profile All; Page 2: drilled through on UHNW with Keep all filters on). I asked for a critique against the same checklist, at least five suggestions, and the top 3 changes.

**Claude Desktop's top 3:**
1. Fix the waterfall: grey prior-year bar, orange net-flows step, and a label of $77.5M instead of "$0.1bn".
2. Add the UHNW flows-vs-market split to Page 2, and give Page 2 insight titles.
3. Cut Page 1 clutter: replace or collapse the region chart, move the Market Change paragraph into a tooltip, and make the slicer a dropdown.

**What it said already works:** insight titles on Page 1, bars from zero (including the waterfall), a color-blind-safe orange/blue pair, and a clear Z reading order.

| # | Claude Desktop's suggestion | Check against the report/data | Decision | Reason / what changed |
|---|---|---|---|---|
| 10 | The waterfall's net-flows step is labeled "$0.1bn" while the card says "$77.51M"; the rounding hides the key number. | True. | **Accept** | Waterfall labels are now in $M with one decimal: $10,645.0M → +$77.5M → +$2,007.1M → $12,729.6M. |
| 11 | Make the prior-year bar grey and the net-flows step orange, so orange is the one accent for "new money". | True as a fault. | **Reject** | Same limit as round-1 row 7: the native waterfall colors bars only by increase / decrease / total, so one step can't be recolored. |
| 12 | Page 2 doesn't answer the page's question for UHNW. Add a small waterfall for the drilled tier. | True. | **Accept** | Added a tier waterfall between the trend and the table: "UHNW: Markets drove 99% of 2024 AUM growth; net flows added only $8.1M" ($8,067.0M + $8.1M + $1,572.5M = $9,647.6M). |
| 13 | Page 2 titles only describe the page. Use insight titles such as "Top 10 UHNW clients hold 8.1% of tier AUM". | True; 8.1% matches the reconciled `Top 10 Client Share · Page 2 \| 2024 \| UHNW` (0.0813). | **Accept** | New dynamic title `[Title Top 10]`. *Bug found while checking:* the first version read **100.0%**, because the title is evaluated inside the table's own Top-10 filter. Fixed with `REMOVEFILTERS ( dim_client[Client] )`, and the same fix applied to the table's alt text. |
| 14 | Units are inconsistent: "$8.14B" in a title, "$9.65bn" on the cards. | True. | **Accept** | Every text measure (titles, subtitles, alt text) now writes "bn" like the cards. |
| 15 | Alpha is blue/orange on Page 2, but those colors mean market change and net flows on Page 1. Use neutral ink plus the sign. | True. | **Accept** | Removed the alpha font color. The sign carries the meaning (Tracy Smith −0.71%). |
| 16 | Remove the Ending AUM data bars: they look like a selection highlight and barely vary ($74.4M–$82.4M). | True that they barely vary, and $74.4M–$82.4M is correct. | **Adapt** | Kept them, because the assignment requires conditional formatting on the top-10 table. Changed them to light grey so they no longer look like a selection. |
| 17 | Replace or drop the region chart: its flow segments are too thin to label. | True about the labels. | **Reject** | The assignment requires the split **by region**. The chart's flat result is itself the finding ("every region grew 19.3% to 20.5%"). |
| 18 | Move the "About Market Change" paragraph into a tooltip. | n/a | **Reject** | The assignment requires the caveat in a **visible** text box or subtitle on the page. |
| 19 | Shrink Page 2's empty top band and the back-button card so the charts get more height. | True. | **Accept** | Header row moved up and the bottom visuals made taller. |
| 20 | Recapture `page2.png` from `hw07.pbix`: its title bar showed `hw07_build3`, saved at 7:08 PM. | **True.** A good catch: the screenshot had been taken before the file was saved under its final name. | **Accept** | Both screenshots retaken from `hw07.pbix` (title bar "hw07 · Last saved 8:01 PM"). |

**A claim Claude Desktop made that was wrong:**

**"The year slicer is an open radio list and takes up a large block… switch it to a collapsed dropdown."** The slicer was already a dropdown: the round-1 critique had changed it, and the Filters pane shows its visual-level filter. The screenshot was taken with the dropdown *open*, to show that 2024 is selected and that "(Blank)" is gone. Claude Desktop read that open list as the slicer's permanent style. Like Claude's round-1 error, this is a reading mistake that only checking the actual report reveals. No change was made.

## Before / after (round 2, Page 2)

| Before (round 1 final) | After (round 2) |
|---|---|
| ![Before round 2](after.png) | ![After round 2](after_round2.png) |
