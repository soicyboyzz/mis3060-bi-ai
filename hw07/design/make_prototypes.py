"""HW7 Part A.5 - three prototype visuals for the flows-vs-market split, drawn only from
data/growth_extract.csv (2024 rows). Each one is a visual that exists in Power BI Desktop.

  1. Waterfall      - firm bridge: Dec-2023 AUM + net flows + market change = Dec-2024 AUM
  2. Stacked bar    - growth as % of opening AUM, split flows / market, by tier and by region
  3. Clustered bar  - the same split in dollars by tier (to show what dollars hide)

Balances (ending_aum, ending_aum_ly) are added only across tiers/regions within 2024, never
across years. Run from the repository root:  python hw07/design/make_prototypes.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

plt.rcParams["text.parse_math"] = False
HW = Path(__file__).resolve().parent.parent
OUT = HW / "design" / "prototypes"
OUT.mkdir(parents=True, exist_ok=True)

ACCENT, MARKET, GREY, INK = "#E69F00", "#0072B2", "#9aa5b1", "#1f2933"

d = pd.read_csv(HW / "data" / "growth_extract.csv")
y = d[d.year == 2024]
firm = y[["ending_aum_ly", "net_flows", "market_change", "ending_aum"]].sum()


def clean(ax):
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=INK)


# ---------------------------------------------------------------- 1. waterfall
fig, ax = plt.subplots(figsize=(9, 5.2), dpi=120)
steps = [("Dec 2023 AUM", 0, firm.ending_aum_ly, GREY),
         ("Net flows", firm.ending_aum_ly, firm.net_flows, ACCENT),
         ("Market change", firm.ending_aum_ly + firm.net_flows, firm.market_change, MARKET),
         ("Dec 2024 AUM", 0, firm.ending_aum, GREY)]
for i, (lab, base, val, col) in enumerate(steps):
    ax.bar(i, val / 1e9, bottom=base / 1e9, color=col, width=0.6)
    top = (base + val) / 1e9
    txt = f"${val/1e9:,.2f}B" if lab.startswith("Dec") else (f"+${val/1e6:,.1f}M" if abs(val) < 1e9 else f"+${val/1e9:,.2f}B")
    ax.text(i, top + 0.15, txt, ha="center", color=INK, fontsize=10, weight="bold")
ax.set_xticks(range(4), [s[0] for s in steps])
ax.set_ylim(0, 14.5)
ax.set_ylabel("AUM ($B)")
share = firm.market_change / (firm.ending_aum - firm.ending_aum_ly)
ax.set_title(f"Markets drove {share:.0%} of 2024 AUM growth; net flows added only ${firm.net_flows/1e6:,.1f}M",
             loc="left", fontsize=12, weight="bold", color=INK)
clean(ax)
fig.text(0.01, 0.005, "Option 1 - Waterfall (Power BI: Waterfall chart). Market change = residual: performance plus fees and other cash effects.",
         fontsize=7.5, color="#52606d")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(OUT / "option1_waterfall.png")
plt.close(fig)


# --------------------------------------------- 2. stacked bar, % of opening AUM
def rates(by):
    g = y.groupby(by)[["ending_aum_ly", "net_flows", "market_change"]].sum()
    g["flow_rate"] = g.net_flows / g.ending_aum_ly * 100
    g["mkt_rate"] = g.market_change / g.ending_aum_ly * 100
    g["yoy"] = g.flow_rate + g.mkt_rate
    return g.sort_values("yoy")            # barh draws bottom-up, so the largest ends on top


fig, axes = plt.subplots(1, 2, figsize=(12, 5), dpi=120, sharex=True)
for ax, by, title in [(axes[0], "client_tier", "By client tier"), (axes[1], "region", "By region")]:
    g = rates(by)
    ax.barh(g.index, g.flow_rate, color=ACCENT, label="Net flows (organic growth)")
    ax.barh(g.index, g.mkt_rate, left=g.flow_rate, color=MARKET, label="Market change")
    for i, (k, r) in enumerate(g.iterrows()):
        ax.text(r.yoy + 0.3, i, f"{r.yoy:.1f}%  (flows {r.flow_rate:.1f}%)", va="center", fontsize=8.5, color=INK)
    ax.set_xlim(0, 28)
    ax.set_title(title, loc="left", fontsize=10.5, color=INK)
    ax.set_xlabel("2024 AUM growth, % of Dec-2023 AUM")
    clean(ax)
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="upper right", ncol=2, frameon=False, fontsize=9)
fig.suptitle("Every segment grew ~19-20%; only Retail got half of it from new money",
             x=0.01, ha="left", fontsize=12, weight="bold", color=INK)
fig.text(0.01, 0.005, "Option 2 - Stacked bar of rates (Power BI: Stacked bar chart, two measures). Bar length = AUM YoY %.",
         fontsize=7.5, color="#52606d")
fig.tight_layout(rect=(0, 0.03, 1, 0.95))
fig.savefig(OUT / "option2_stacked_rate_bars.png")
plt.close(fig)


# ------------------------------------------------- 3. clustered bar, dollars
g = y.groupby("client_tier")[["net_flows", "market_change"]].sum().sort_values("market_change", ascending=False)
fig, ax = plt.subplots(figsize=(9, 5), dpi=120)
x = range(len(g))
ax.bar([i - 0.2 for i in x], g.net_flows / 1e6, width=0.4, color=ACCENT, label="Net flows")
ax.bar([i + 0.2 for i in x], g.market_change / 1e6, width=0.4, color=MARKET, label="Market change")
for i, (k, r) in enumerate(g.iterrows()):
    ax.text(i - 0.2, r.net_flows / 1e6 + 20, f"${r.net_flows/1e6:,.1f}M", ha="center", fontsize=8.5, color=INK)
    ax.text(i + 0.2, r.market_change / 1e6 + 20, f"${r.market_change/1e6:,.0f}M", ha="center", fontsize=8.5, color=INK)
ax.set_xticks(list(x), g.index)
ax.set_ylabel("2024, $M")
ax.legend(frameon=False)
ax.set_title("UHNW's $1.57B market gain dominates; Retail's new money is barely visible",
             loc="left", fontsize=12, weight="bold", color=INK)
clean(ax)
fig.text(0.01, 0.005, "Option 3 - Clustered column in dollars (Power BI: Clustered column chart).",
         fontsize=7.5, color="#52606d")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(OUT / "option3_clustered_dollars.png")
plt.close(fig)
print("3 prototypes ->", OUT)
