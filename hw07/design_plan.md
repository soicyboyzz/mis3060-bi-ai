# HW7 Design Plan: Where Did 2024 Growth Come From?

**Student:** Aiden James Dumm · MIS3060 Business Intelligence with AI · Villanova University

Sections 1–4 were written before opening Power BI. Section 5 records the Claude prototypes and Section 6 the formatting measure (added after Page 1 was built).

---

## 1. Audience and question

- **Audience:** Wildcat Capital's managing director. This is a *strategic* reader (Week 11, slide 30) who needs a few KPIs, a comparison with last year, and the exceptions, not detail tables.
- **Question:** "Where did 2024 growth come from, markets or new money, and which client segments and regions drove it?"
- **The 10-second takeaway:** AUM grew **19.6%** ($10.64B → $12.73B) in 2024, and **96% of that came from market change, not new money**. Net flows added only $77.5M (0.73% of opening AUM). **Retail is the exception:** about half of its growth was new money (9.9% organic vs. 9.3% market). Every region looks alike, at 19.3–20.5% growth, with net flows contributing under 1 point in each.

These figures come from `data/growth_extract.csv`, which matches the HW6 Power BI values to the cent for 2024 (firm and every tier). They'll be reconciled again for HW7 in Part D.

## 2. Wireframes

Both are 16:9 and drawn as labeled boxes by `design/make_wireframes.py`.

| Page | File |
|---|---|
| Page 1, Growth Drivers | ![Page 1 wireframe](design/wireframe_page1_growth_drivers.png) |
| Page 2, Segment Detail (drill-through) | ![Page 2 wireframe](design/wireframe_page2_segment_detail.png) |

**Page 1 layout (Z-pattern, overview → detail):** the year and risk-profile slicers sit top-left, then four KPI cards across the top. The Market Change caveat runs directly under the cards, because those cards are where the reader first sees the number. The firm-level waterfall bridge is on the left, and the tier and region breakdowns are stacked on the right. That's 7 objects besides the slicers and caveat, within the 5 ± 2 rule.

**Page 2 layout:** back button and a dynamic subtitle, then five KPI cards, then the monthly AUM trend (left) and the top-10 client table (right). *As built, after the Claude Desktop critique, a small waterfall for the drilled tier sits between the trend and the table, so Page 2 also answers "markets or new money?" for that tier.*

## 3. Visual choices (Week 11 framework)

Data types: `year` is interval (time); `client_tier` is ordinal (Retail < HNW < UHNW); `region` is nominal; every measure is ratio. AUM is a **balance** (taken at the last snapshot, never summed across months); net flows and market change are **flows** (summed over the year).

### Page 1

| # | Visual | Dimension(s) | Measures | Analysis type | Why this visual |
|---|---|---|---|---|---|
| K1–K4 | **Cards**: Ending AUM (comparison: AUM YoY %), Net Flows, Market Change, Organic Growth Rate | none (the slicer sets the year) | 1 each | Comparison vs. last year | Strategic audience: value + comparison + context (slide 30). Slide 17 prefers a Card with a comparison over a Gauge. |
| V1 | **Waterfall**: Dec 2023 AUM → + Net flows → + Market change → Dec 2024 AUM | Bridge step (3 ordered steps) | 1 (`[Bridge Value]`) | Composition of a change | Slide 17 names the waterfall for exactly this: "AUM bridge: start + flows + market = end". Bar *length* (the most accurate channel) makes it obvious that the flows step is a sliver next to the market step. The bars run from zero, and the start/end totals keep the scale honest. |
| V2 | **Stacked bar** by client tier: `[Organic Growth Rate]` + `[Market Change Rate]` | 1 ordinal, 3 categories | 2, same unit (% of opening AUM) | Composition (part-to-whole of each tier's growth) and comparison across tiers | Each bar's total length = AUM YoY %, and the two segments show where it came from. **% of opening AUM, not dollars:** in dollars UHNW (76% of AUM) dwarfs Retail (4%) and Retail's bar would disappear, which is the same problem slide 34 shows for a stacked area. As rates, the tiers are comparable and Retail's large flows segment stands out. Dollar amounts go in the tooltip. Horizontal bars leave room for labels. |
| V3 | **Stacked bar** by region: same two measures | 1 nominal, 5 categories | 2, same unit | Composition and comparison | Same encoding as V2, so the reader learns it once (controlled repetition, slide 28). Sorted by AUM YoY %. Slide 6 notes say not to use maps: Wildcat zip codes don't match states. |
| T1 | **Text box**: Market Change caveat | none | none | none | Required, and it heads off the most likely misreading ("markets returned 19%"). |

**Why not a 100% stacked bar for V2 and V3?** It would hide that the tiers grew by about the same total, and it breaks when a year has negative market change. 2022's market change was −$778M, and the year slicer can select 2022. A plain stacked bar handles negative segments, drawn left of zero.

### Page 2

| # | Visual | Dimension(s) | Measures | Analysis type | Why this visual |
|---|---|---|---|---|---|
| K1–K5 | **Cards**: Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps), AUM-Weighted Alpha (with Alpha Signal as its label) | the drilled tier | 1 each | Status | Strategic and operational summary of one segment at a glance |
| V1 | **Line chart**: monthly Ending AUM | `dim_date[month]` (interval, 12 points) | 1 (a balance) | Comparison over time | Slide 13: time on the x-axis → a line. AUM is a balance, so each month's point is that month's snapshot, never a running sum. The y-axis may zoom (it's a line, not bars) but will be labeled. |
| V2 | **Table**: top 10 clients by Ending AUM | client (nominal, many) | 3 (Ending AUM, AUM YoY %, AUM-Weighted Alpha) | Ranking | Slide 17: Table/Matrix for detail and conditional formatting. Data bars on Ending AUM (length again; light grey so they don't look like a selection). Alpha is shown in neutral ink with its sign. A blue/orange alpha color was tried and then removed after the Claude Desktop critique: on Page 1 those colors mean market change and net flows. |

### Color and accessibility (applied to both pages)
- **One accent:** net flows (the "new money" the question asks about) in orange `#E69F00`. Market change is blue `#0072B2`, and totals are grey. This is a blue/orange pair, not red/green, so it is safe for red–green color blindness (slide 24).
- The same colors mean the same things on every visual and on Page 2.
- Data labels carry the meaning without color: signed % values on the bars, and $ in readable units ($B, $M).
- Bars and columns start at zero (slide 23). Insight titles, not field lists (slide 21).

## 4. Interaction plan

| Feature | Setting | Why |
|---|---|---|
| **Slicer 1** | `dim_date[year]`, single-select dropdown, saved with **2024** selected. A visual-level filter "year is not blank" hides the blank member that the inactive `client_since` relationship adds. | Required. Single-select because `[Ending AUM LY]` and the bridge only make sense for one year at a time. *(Built as a dropdown after the design critique, so the selected year is always visible.)* |
| **Slicer 2** | `dim_client[risk_profile]` (6 values), multi-select dropdown | Lets the MD ask "is the pattern the same for aggressive vs. conservative clients?" It doesn't duplicate the tier or region axes, so no visual is filtered down to one bar. |
| **Edited interactions** | None planned. Cross-highlighting stays on between V2 and V3 (click Retail → see Retail's split by region). The cards and waterfall will be checked: clicking a tier should filter them to that tier, which is the expected behavior. | Every interaction will be listed and checked in the Part D filter audit. |
| **Drill-through** | Page 2 drill-through field `dim_client[client_tier]`, **Keep all filters = On**, so the year and risk-profile selections carry over. Optional second field: `dim_advisor[region]`. Source: right-click a tier bar on V2. | "Details on demand" (slide 29). |
| **Back button** | The default back arrow on Page 2 | Navigation (slide 28) |
| **Tooltips** | V2 and V3 tooltips add `[Net Flows]`, `[Market Change]` and `[Ending AUM LY]` in $ | The bars show rates, so the tooltip gives the dollar size on demand. |
| **Page 2 visibility** | Hidden from the page tabs; reached only by drill-through | It makes no sense without a tier selected. |

**Measures to add** (on top of the HW6 library: Ending AUM, Ending AUM LY, AUM YoY %, Ending Clients, Avg AUM per Client, Fee Yield (bps), Organic Growth Rate, AUM-Weighted Alpha, Alpha Signal, Top 10 Client Share, Total Fees, Net Flows):

```DAX
Market Change =
IF ( NOT ISBLANK ( [Ending AUM LY] ), ( [Ending AUM] - [Ending AUM LY] ) - [Net Flows] )

Market Change Rate = DIVIDE ( [Market Change], [Ending AUM LY] )
```

`[Market Change]` is the assignment's formula with one guard added during the Part D review. DAX treats a blank `[Ending AUM LY]` as 0 in arithmetic, so for 2020 (no prior year) the bare formula returns about $8B of "market change": the whole opening book. The `IF` returns blank instead, which matches the extract, where 2020 `market_change` is blank. The 2021–2024 values are unchanged.

The waterfall uses a small disconnected table `Bridge Step` (`Step`, `Order`: "Prior-year AUM" 1, "Net flows" 2, "Market change" 3) and a `[Bridge Value]` measure that returns `[Ending AUM LY]`, `[Net Flows]` or `[Market Change]` for each step. Power BI can't rename the waterfall's automatic **Total** bar, so the subtitle says "= Dec AUM (Total)".

**As built:** every measure, the `Bridge Step` table and the `dim_client[Client]` column (name + id, so two clients with the same name stay separate rows in the top-10 table) are defined in `dashboard/model/measures.json` and applied by `scripts/02_apply_model.ps1`. Both report pages are generated by `scripts/03_build_report.py` (see `README.md`).

## 5. Prototypes with Claude

**Extract:** `scripts/00_make_extract.py` → `data/growth_extract.csv` (75 rows) with a balance/flow README in `data/README.md`. The script review is logged in `README.md`.

**Advisor prompt** (following the Week 11 chart-advisor pattern, slide 33):

> Wildcat Capital's managing director asks: "Where did 2024 AUM growth come from, markets or new money, and which client segments and regions drove it?" The attached growth_extract.csv has one row per year × client_tier × region. `ending_aum` and `ending_aum_ly` are **balances**: you may add them across tiers or regions within one year, but **never across years**. `net_flows` and `market_change` are **flows**. Data types: year = interval/time (5), client_tier = ordinal (3), region = nominal (5). Recommend **three** visuals for the flows-vs-market split that exist in **Power BI Desktop** (no Sankey or native box plot), rank them, explain each in comparison / composition / relationship / distribution terms, and say what each option hides. Then draw all three from the file. Do not add years or values that are not in the file.

**How the prototypes were made:** Claude drew all three options from the 2024 rows of `growth_extract.csv` only, with `design/make_prototypes.py`, so they can be regenerated and every number traces to the extract. The images are in `design/prototypes/`.

| Option | Prototype | Analysis type Claude claimed | Shows well | Hides | My rank |
|---|---|---|---|---|---|
| 1. **Waterfall** (Power BI *Waterfall chart*) | ![Option 1](design/prototypes/option1_waterfall.png) | Composition of a change (part-to-whole of the year's AUM change) | The firm-level answer in one glance: $10.64B + $77.5M flows + $2.01B market = $12.73B. The flows step is a sliver, so "markets, not new money" needs no reading. | Every segment. It's firm-level only, so Retail's different story is invisible. A breakdown field per tier would stack three tiny flow bars that can't be compared. | **1 (Page 1, firm level)** |
| 2. **Stacked bar of rates by tier and region** (Power BI *Stacked bar chart*, two measures) | ![Option 2](design/prototypes/option2_stacked_rate_bars.png) | Composition (flows vs. market within each segment) and comparison across segments | Segments of very different sizes on one scale. Bar length = AUM YoY %, so all segments clearly grew alike, and Retail's 9.9-point flows segment stands out against 0.1–1.2 for the others. | Dollar size. Retail's 9.9% is only $44.2M, and UHNW's 19.5% market is $1.57B. That's why the plan puts $ in the tooltip and keeps the firm $ on the cards. | **1 (Page 1, segment breakdowns)** |
| 3. **Clustered column in dollars by tier** (Power BI *Clustered column chart*) | ![Option 3](design/prototypes/option3_clustered_dollars.png) | Comparison (nominal dimension, two measures, same unit) | Where the dollars are: UHNW's $1.57B of market change is most of the firm's growth. | Retail's story: its $44.2M flows bar is about 3% of the axis. The y-axis is set by one bar, so the reader can't compare flows across tiers at all. | 3 (rejected) |

**What I'll build:** options 1 **and** 2 together, as Section 3 planned. The waterfall answers "markets or new money?" at the firm level. The stacked rate bars answer "which segments and regions drove it?" without UHNW's size flattening the others. Option 3 uses the right channel (length), but its unit (dollars) hides the one segment that differs. That's the same problem slide 34 shows for a stacked area, where UHNW dominates and Retail disappears.

**What Claude got wrong** (each one was caught by checking against the extract):
1. **Overstated how similar the regions are.** Claude's first description said every region grew "about 19–20%". The extract gives 19.3% (Southeast) to **20.5% (Midwest)** and 20.4% (West). The conclusion holds, but the range was wrong. Fixed in Section 1.
2. **Hid a bar with the legend.** The first render of option 2 put the legend on top of the Retail bar, the one bar the chart exists to show. The legend was moved above the panels.
3. **Rendered text as math.** In the first wireframe draft, the dynamic title "rose from $X to $Y" was drawn as a math formula, because the plotting library reads `$…$` as LaTeX. The labels were fixed so the dollar signs print literally.

What Claude did **not** do: it never added `ending_aum` across years, never invented a 2025 point or a target, and labeled market change as a residual rather than an investment return. Every number on the three prototypes matches the table below.

### Second opinion: the same prompt in Claude Desktop

I also ran the advisor prompt above in **Claude Desktop**, with `growth_extract.csv` and `data/README.md` attached. Its three drawings are in `design/prototypes/claude_desktop/`.

| Rank | Claude Desktop's option | Analysis type it claimed | Shows well | Hides | My assessment |
|---|---|---|---|---|---|
| 1 | **Waterfall** (Dec 2023 → + net flows → + market change → Dec 2024) | Composition of the change | "Markets or new money?" in one look; the $77.5M step is tiny next to $2.01B | Tiers, regions and history | Same as my option 1. **Built.** |
| 2 | **Stacked column in points of Dec 2023 AUM**, by tier and by region | Comparison across segments, with composition inside each bar | Every segment grew about the same, and Retail's flows stand out | Dollar size ($44M for Retail vs $1.57B for UHNW) | Same idea as my option 2, drawn as columns. I built it as horizontal **bars** so the labels have room. **Built.** |
| 3 | **Scatter of the 15 tier × region cells** (x = market points, y = flow points, size = opening AUM) | Relationship and distribution | Retail cells sit apart (high flows, lower market gain), and Retail Midwest (4.7 flow points) is the outlier among them | Totals; HNW and UHNW points overlap | A new option I hadn't considered, and a good analyst view. **Not built:** a scatter asks a strategic reader to decode two axes plus marker size, and it can't show the firm total. |

![Claude Desktop option 3](design/prototypes/claude_desktop/3_scatter_cells.png)

**Checked against the extract:** every number Claude Desktop quoted is right: $2.08B gain, 96% market and 4% flows, Retail at 4% of AUM and 57% of net flows, Retail Midwest at 4.73 flow points, and HNW/UHNW cells at 0.03–1.58 flow points and 17.5–20.7 market points.

**What Claude Desktop got wrong or glossed over:**
1. **The stacked chart's title says "Every segment grew ~19–20%".** The Midwest grew 20.5% and the West 20.4%. This is the same rounding overstatement I caught in my own first description (see Claude's error 1 above).
2. **Its colors are the reverse of the dashboard's.** Net flows are blue and market change is orange. Claude Desktop flagged this itself. If the prototype were put next to the dashboard, the same color would mean opposite things.
3. **It never added `ending_aum` across years.** All three charts use 2024 rows only, so the balance rule in the prompt was followed.

**Numbers to check against (2024):**

| | Ending AUM LY | Net flows | Market change | Ending AUM |
|---|---:|---:|---:|---:|
| Firm | $10,644,971,737.00 | $77,513,055.26 | $2,007,087,286.60 | $12,729,572,078.86 |
| HNW | $2,130,154,150.42 | $25,227,406.26 | $393,139,597.65 | $2,548,521,154.33 |
| Retail | $447,795,648.67 | $44,184,047.61 | $41,472,801.61 | $533,452,497.89 |
| UHNW | $8,067,021,937.91 | $8,101,601.39 | $1,572,474,887.34 | $9,647,598,426.64 |

## 6. Claude-assisted formatting measure

Added after Page 1 was built. The formatting measures are dynamic titles and a field-value font color. The one documented here in full is the **tier chart's insight title**, `[Title Tier Split]`. The other two follow the same pattern: `[Title Bridge]` (waterfall) and `[Title Region Split]`.

**What Claude was asked:** "Write a DAX measure for the title of a stacked bar of growth by client tier. It should name the tier that gets the most from new money and say how much of its growth came from net flows. It must work for any year on the slicer, and must not break when a year has no prior year."

**Claude's draft:**
```DAX
Title Tier Split =
VAR T = ADDCOLUMNS ( VALUES ( dim_client[client_tier] ), "@org", [Organic Growth Rate], "@yoy", [AUM YoY %] )
VAR Top = TOPN ( 1, T, [@org], DESC )
VAR TierName = MAXX ( Top, dim_client[client_tier] )
VAR Org = MAXX ( Top, [@org] )
VAR Yoy = MAXX ( Top, [@yoy] )
RETURN
    IF ( ISBLANK ( Org ), "Growth split by client tier",
         TierName & " gets the most from new money: " & FORMAT ( Org, "0.0%" ) & " of its "
             & FORMAT ( Yoy, "0.0%" ) & " growth came from net flows" )
```

**Final DAX** (in the model):
```DAX
Title Tier Split =
VAR T = ADDCOLUMNS ( VALUES ( dim_client[client_tier] ), "@org", [Organic Growth Rate], "@yoy", [AUM YoY %] )
VAR TopRow = TOPN ( 1, T, [@org], DESC )
VAR TierName = MAXX ( TopRow, dim_client[client_tier] )
VAR Org = MAXX ( TopRow, [@org] )
VAR Yoy = MAXX ( TopRow, [@yoy] )
RETURN
    IF ( ISBLANK ( Org ), "Growth split by client tier",
         TierName & " gets the most from new money: net flows added " & FORMAT ( Org * 100, "0.0" )
             & " points (total AUM change " & FORMAT ( Yoy, "+0.0%;-0.0%" ) & ")" )
```
For 2024 it renders: **"Retail gets the most from new money: net flows added 9.9 points (total AUM change +19.1%)."**

**What I changed and why:**
1. **`VAR Top` → `VAR TopRow`.** The draft didn't run: `TOP` is a reserved word in DAX, so the engine rejected it ("The syntax for 'Top' is incorrect"). A second Claude draft, the trend title, had the same problem with `VAR FirstDate`, which is a DAX function name.
2. **"9.9% of its 19.1% growth" → "net flows added 9.9 points".** The draft reads as if 9.9% *of* the 19.1% came from flows, which would be about 1.9 points. Both numbers are percentages of opening AUM, so "points" says what they really are.
3. **"… of its 19.1 points of growth" → "(total AUM change +19.1%)".** My first fix only worked for 2024. Testing the title for every year on the slicer showed nonsense when market change is negative: 2022 read "net flows added 11.5 of its -5.6 points of growth", and 2023 read "12.8 of its 10.8". In those years Retail's flows are larger than its total change. The final wording states the two numbers side by side, which is true in every year.
4. **Kept:** the `ISBLANK` fallback (2020 has no prior year, so the title becomes a neutral label), and `TOPN` over `VALUES`, so the title still names the right tier when the risk-profile slicer changes the mix.

**Checked:** the title's numbers equal the reconciled `Organic Growth Rate · 2024 | Retail` (0.098670) and `AUM YoY % · 2024 | Retail` (0.191286). With the slicer on 2020, the title falls back to "Growth split by client tier".

**Other formatting measures on the pages:**
- `[Title Bridge]` (waterfall): "Markets drove 96% of 2024 AUM growth; net flows added only $77.5M". It has separate wording for a year with no prior year (2020) and for a market loss (2022: "Markets cut AUM by $0.78B in 2022; net flows added $75.6M").
- `[Title Bridge Segment]` and `[Title Top 10]` (Page 2 insight titles, added after the Claude Desktop critique), for example "UHNW: Markets drove 99% of 2024 AUM growth; net flows added only $8.1M" and "Top 10 UHNW clients hold 8.1% of the tier's AUM". The second one uses `CALCULATE ( [Top 10 Client Share], REMOVEFILTERS ( dim_client[Client] ) )`. Without that, the table's own Top N filter made it read **100.0%**, which I caught on the rendered page.
- `[Alpha Font Color]` (blue/orange on the alpha column) was built and then **removed** after the Claude Desktop critique, because those colors already mean net flows and market change on Page 1. The measure stays in the model but is unused.
- `[Sub …]` card subtitles: for example "+19.6% vs Dec 2023 ($10.64B)", the comparison required on the Ending AUM card.
- `[Alt …]`: dynamic alt text (fx) on every chart and card. For example, the tier chart's alt text reads "Stacked bar by tier, % of prior-year AUM: HNW 19.6% (flows 1.2%); UHNW 19.6% (flows 0.1%); Retail 19.1% (flows 9.9%)." Every number comes from the same measures as the visual. Slicers, the header and the caveat text box have static alt text.
