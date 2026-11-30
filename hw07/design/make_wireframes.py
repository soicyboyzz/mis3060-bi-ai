"""Draw the HW7 page wireframes (16:9) as labeled boxes. Output dir is argv[1]."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams["text.parse_math"] = False

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

INK, MUTED, LINE = "#1f2933", "#52606d", "#9aa5b1"
FILL = {"card": "#eef4fb", "chart": "#fff7ec", "slicer": "#f0f4f0", "text": "#f7f7f7", "table": "#f5f0fa", "nav": "#ffffff"}


def box(ax, x, y, w, h, kind, num, title, lines):
    sub = 2.6 if h < 10 else 3.6
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.6",
                                fc=FILL[kind], ec=LINE, lw=1.2))
    ax.text(x + 0.8, y + h - 1.2, f"{num}  {title}", fontsize=9.5, weight="bold", color=INK, va="top")
    ax.text(x + 0.8, y + h - sub - (0.4 if h < 10 else 0), "\n".join(lines), fontsize=7.4, color=MUTED, va="top", linespacing=1.35)


def page(fname, heading, items, footer):
    fig, ax = plt.subplots(figsize=(16, 9), dpi=110)
    ax.set_xlim(0, 160); ax.set_ylim(0, 90); ax.axis("off")
    ax.add_patch(FancyBboxPatch((0.5, 0.5), 159, 89, boxstyle="square,pad=0", fc="white", ec=INK, lw=1.5))
    title, q = heading.split("   |   ")
    ax.text(2, 88, title, fontsize=13, weight="bold", color=INK, va="top")
    ax.text(2, 84.6, q, fontsize=10, color=MUTED, va="top")
    for it in items:
        box(ax, *it)
    ax.text(2, 1.6, footer, fontsize=6.6, color=MUTED, style="italic")
    fig.savefig(OUT / fname, bbox_inches="tight")
    plt.close(fig)


page("wireframe_page1_growth_drivers.png",
     "Page 1 - Growth Drivers   |   Q: Where did 2024 AUM growth come from - markets or new money - and which segments/regions drove it?",
     [
        (2, 68, 28, 12, "slicer", "S1", "Slicer: Year", ["dim_date[year], single select", "saved with 2024 selected"]),
        (2, 54, 28, 12, "slicer", "S2", "Slicer: Risk profile", ["dim_client[risk_profile]", "multi-select dropdown;", "filters every visual"]),
        (32, 68, 31, 12, "card", "K1", "Card: Ending AUM", ["[Ending AUM]  e.g. $12.73B", "Reference label: [AUM YoY %] vs prior year", "Q: How big is the book now?"]),
        (64, 68, 31, 12, "card", "K2", "Card: Net Flows", ["[Net Flows]  e.g. $77.5M", "Q: How much new money came in?"]),
        (96, 68, 31, 12, "card", "K3", "Card: Market Change", ["[Market Change]  e.g. $2.01B", "Q: How much came from everything else?"]),
        (128, 68, 30, 12, "card", "K4", "Card: Organic Growth Rate", ["[Organic Growth Rate]  e.g. 0.73%", "Q: New money as % of opening AUM"]),
        (2, 9, 60, 43, "chart", "V1", "Waterfall: 2024 AUM bridge", [
            "Category: Bridge Step (disconnected table)",
            "   Dec prior-year AUM -> Net flows -> Market change",
            "   -> Total = Ending AUM",
            "Y: [Bridge Value] = SWITCH on the step",
            "Colors: net flows = accent (orange), market = blue,",
            "   start/total = grey; increase/decrease by sign",
            "Title (dynamic measure): 'Markets drove 96% of",
            "   2024 growth; net flows added $77.5M'",
            "Q: Markets or new money - firm level?",
            "Tooltip: $ and % of opening AUM"]),
        (64, 33, 94, 23, "chart", "V2", "Stacked bar: growth split by client tier (% of opening AUM)", [
            "Y axis: dim_client[client_tier] (sorted by AUM YoY % desc)",
            "X: [Organic Growth Rate] (accent orange) + [Market Change Rate] (blue); X axis starts at 0",
            "   bar length = AUM YoY %; $ amounts in the tooltip ([Net Flows], [Market Change], [Ending AUM LY])",
            "Title: 'Retail is the only tier where new money matters: half its growth'",
            "Q: Which tiers grew from new money vs markets?   Drill-through source -> Page 2"]),
        (64, 9, 94, 22, "chart", "V3", "Stacked bar: growth split by region (% of opening AUM)", [
            "Y axis: dim_advisor[region] (sorted by AUM YoY % desc)",
            "X: [Organic Growth Rate] + [Market Change Rate], same colors and order as V2, X starts at 0",
            "Title: 'Every region grew ~19-20%, almost all from markets'",
            "Q: Did any region win more new money?   (optional drill-through on region)"]),
        (32, 58, 126, 8, "text", "T1", "Text box: Market Change caveat (directly under the KPI row)", [
            "'Market Change = AUM change not explained by net flows: investment performance plus fees, dividends and other cash effects. A residual, not a measured return.'"]),
     ],
     "Layout: Z-pattern - slicers + KPIs on top, firm bridge left, breakdowns right.  One accent (net flows, orange #E69F00); market change blue #0072B2; grey for totals.  "
     "Every visual has fx alt text.  Edited interactions: none (cross-highlight only between V2 and V3).")

page("wireframe_page2_segment_detail.png",
     "Page 2 - Segment Detail (drill-through)   |   Q: For this client tier, how big is it, how well is it doing, and who are its largest clients?",
     [
        (2, 70, 30, 10, "nav", "B", "Back button", ["Power BI back arrow (auto-added", "on a drill-through page)"]),
        (34, 70, 124, 10, "text", "T", "Dynamic subtitle (card / text box bound to a measure)", [
            "SELECTEDVALUE(dim_client[client_tier]) & \" clients - \" & SELECTEDVALUE(dim_date[year])  ->  e.g. 'UHNW clients - 2024'",
            "Drill-through well: dim_client[client_tier], Keep all filters = On (year + risk profile carry over)"]),
        (2, 56, 30, 12, "card", "K1", "Card: Ending AUM", ["[Ending AUM]", "Q: Size of the segment"]),
        (33, 56, 30, 12, "card", "K2", "Card: Ending Clients", ["[Ending Clients]", "Q: How many clients?"]),
        (64, 56, 30, 12, "card", "K3", "Card: Avg AUM per Client", ["[Avg AUM per Client]", "Q: Typical relationship size"]),
        (95, 56, 30, 12, "card", "K4", "Card: Fee Yield (bps)", ["[Fee Yield (bps)]", "Q: What do we earn on it?"]),
        (126, 56, 32, 12, "card", "K5", "Card: AUM-Weighted Alpha", ["[AUM-Weighted Alpha]", "label: [Alpha Signal]", "Q: Beating the benchmark?"]),
        (2, 9, 72, 45, "chart", "V1", "Line chart: monthly Ending AUM for the segment", [
            "X: dim_date[month_name] (sorted by month)  -  12 points of the selected year",
            "Y: [Ending AUM]  (a balance: one value per month, never summed)",
            "Secondary line (optional): [Ending AUM LY] in grey for the same months",
            "Title: '<tier> AUM rose from $X to $Y in <year>' (dynamic)",
            "Q: How did the segment's AUM move through the year?"]),
        (76, 9, 82, 45, "table", "V2", "Table: top 10 clients by Ending AUM", [
            "Rows: dim_client client name (first + last), dim_advisor[Advisor]",
            "Columns: [Ending AUM], [AUM YoY %], [AUM-Weighted Alpha]",
            "Visual-level filter: client = Top N 10 by [Ending AUM]",
            "Conditional formatting: data bars on Ending AUM;",
            "   blue/orange icons on alpha (sign + icon, not color alone)",
            "Footer card: [Top 10 Client Share] of the tier",
            "Q: Who are the relationships that matter most?"]),
     ],
     "Reached by right-click on a tier bar on Page 1 -> Drill through -> Segment Detail.  Page hidden from the tab bar.  Same fonts, colors and card style as Page 1.")
print("ok")
