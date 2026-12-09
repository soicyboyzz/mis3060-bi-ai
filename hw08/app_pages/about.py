"""About: KPI definitions, data limitations and the audited AI-assisted summary."""
import pandas as pd
import streamlit as st

from wildcat import metrics as m
from wildcat.ui import ctx, filter_caption

c = ctx()
st.title("About this app")
filter_caption("the summary below is fixed to 2024, firm level")

st.markdown("""
**Wildcat Capital Insights** answers the managing director's request: *"Give us one app where we can see how the
firm, each advisor and each client is doing — and trust the numbers."* It rebuilds the Assignment 7 Power BI
report (Growth Drivers + Segment Detail) and adds advisor and client drill-downs. Every KPI comes from
`wildcat/metrics.py`, which is tested against the Assignment 6 / 7 verified values (`tests/test_metrics.py`).
""")

st.subheader("KPI definitions")
defs = pd.DataFrame([
    ("Ending AUM", "ending_aum", "Balance", "Sum of AUM at the last month in the selection. Never summed across months."),
    ("Ending AUM LY", "growth_split", "Balance", "Ending AUM for the prior year. Blank (n/a) for 2020, the first year."),
    ("AUM YoY %", "growth_split", "Rate", "(Ending AUM − Ending AUM LY) ÷ Ending AUM LY."),
    ("Ending Clients", "ending_clients", "Balance", "Clients holding assets at the last month in the selection."),
    ("Net Flows", "net_flows", "Flow", "Deposits − Withdrawals, summed. Dividends, buys, sells and fees are excluded."),
    ("Market Change", "growth_split", "Residual", "(Ending AUM − Ending AUM LY) − Net Flows."),
    ("Organic Growth Rate", "growth_split", "Rate", "Net Flows ÷ Ending AUM LY."),
    ("Total Fees", "total_fees", "Flow", "Sum of fee amounts."),
    ("Effective Fee Rate (bps)", "effective_fee_rate_bps", "Rate", "Fees × 12 × 10,000 ÷ sum of the fee rows' AUM basis."),
    ("Fee Yield (bps)", "fee_yield_bps", "Rate", "Fees × 12 × 10,000 ÷ sum of monthly AUM."),
    ("AUM-Weighted Alpha", "weighted_alpha", "Rate", "Σ(AUM × active alpha YTD) ÷ Σ AUM at the last month, suspect returns excluded."),
    ("Alpha Signal", "alpha_signal", "Label", "Outperforming if alpha ≥ +2.00%, Lagging if ≤ −2.00%, otherwise In line."),
    ("Fee-rate flag", "Advisor Explorer", "Label", "Advisor fee rate more than 5 bps above / below the firm under the same filters."),
], columns=["KPI", "Function", "Type", "Definition"])
st.dataframe(defs, hide_index=True, width="stretch", height=38 + 35 * len(defs),
             column_config={"Function": st.column_config.TextColumn(help="In wildcat/metrics.py")})

st.subheader("Data limitations")
st.markdown("""
- **Synthetic data.** Wildcat Capital is a fictional firm; the Clean CSVs (2020–2024, 2,500 clients, 25 advisors) are
  generated for the course. Patterns are illustrative, not market evidence.
- **Market Change is a residual**, not a measured return: whatever net flows do not explain, so it also absorbs fees
  debited, dividends and any data gaps.
- **Suspect returns.** 3,875 of 129,547 snapshot rows are flagged `is_return_suspect = 1`. They are excluded from
  AUM-weighted alpha (they still count in AUM). The Client Explorer can show or hide them.
- **Current attributes.** Client tier is today's tier, applied to every year. Region comes from the advisor on each
  fact row (the same join as the Power BI model).
- **First year.** 2020 has no prior year, so its growth split shows *n/a*, never zero.
- **Departed clients** have no snapshot rows after they leave, so they drop out of Ending AUM and the client list.
""")

st.subheader("Executive summary for the managing director — 2024")
st.info("**AI-assisted and audited.** Claude drafted this text from the verified 2024 values (pasted as numbers, not "
        "a screenshot); I then rewrote it in my own words, and every number was checked against the table below. "
        "The text is static: the app makes no live AI calls.", icon=":material/fact_check:")

SUMMARY = r"""
In 2024, Wildcat Capital's assets under management (AUM) grew 19.6%, from \$10.64 billion to \$12.73 billion. Most of
that growth didn't come from new money. Market change added \$2.01 billion, while net flows (deposits minus
withdrawals) added only \$77.5 million, an organic growth rate of 0.73%.

Retail clients were the one bright spot. Their \$44.2 million in net flows, 57% of the firm's total, made up 9.9 of
retail's 19.1 points of growth. UHNW clients hold about three-quarters of AUM but added only 0.1 points through flows.
Every region grew between 19.3% and 20.5%, with flows adding less than one point in each.

The firm collected \$48.7 million in fees, an effective rate of 45.5 basis points.

Wildcat's growth depends on the market; a bad year like 2022 could shrink assets quickly. One limitation: Market
Change is whatever is left over, so it also includes fees and dividends.
"""
st.markdown(SUMMARY)
st.caption(f"{len(SUMMARY.split())} words.")

# audit: recompute every number live from metrics.py, next to the value in the text
monthly = c["monthly"]
y = monthly[monthly["year"] == 2024]
g = m.growth_split(monthly, 2024)
tier = {t: m.growth_split(monthly[monthly["client_tier"] == t], 2024) for t in ("Retail", "UHNW")}
reg = {r: m.growth_split(monthly[monthly["region"] == r], 2024)["aum_yoy"] for r in monthly["region"].unique()}
audit = pd.DataFrame([
    ("$12.73 billion Ending AUM", m.money(g["ending_aum"], 2), "ending_aum", "test_firm_kpis_2024 · README row 1"),
    ("19.6% growth", m.pct(g["aum_yoy"]), "growth_split → aum_yoy", "test_growth_split_2024"),
    ("$10.64 billion prior year", m.money(g["ending_aum_ly"], 2), "growth_split → ending_aum_ly", "test_growth_split_2024"),
    ("$2.01 billion market change", m.money(g["market_change"], 2), "growth_split → market_change", "test_growth_split_2024 · README row 3"),
    ("$77.5 million net flows", m.money(g["net_flows"]), "net_flows", "test_firm_kpis_2024 · README row 2"),
    ("0.73% organic growth", m.pct(g["organic_growth"], 2), "growth_split → organic_growth", "test_growth_split_2024"),
    ("Retail $44.2 million flows", m.money(tier["Retail"]["net_flows"]), "growth_split (tier = Retail)", "test_tier_growth_split_2024[Retail]"),
    ("57% of firm flows", m.pct(tier["Retail"]["net_flows"] / g["net_flows"], 0), "net_flows ÷ net_flows", "derived from two tested values"),
    ("Retail 9.9 of 19.1 pts", f"{tier['Retail']['organic_growth']*100:.1f} of {tier['Retail']['aum_yoy']*100:.1f}", "growth_split (Retail)", "HW7 kpi_reconciliation · 2024 | Retail"),
    ("UHNW ~three-quarters of AUM", m.pct(tier["UHNW"]["ending_aum"] / g["ending_aum"], 0), "ending_aum ÷ ending_aum", "test_tier_growth_split_2024[UHNW]"),
    ("UHNW 0.1 pts from flows", f"{tier['UHNW']['organic_growth']*100:.1f}", "growth_split (UHNW)", "HW7 kpi_reconciliation · 2024 | UHNW"),
    ("Regions 19.3%–20.5%", f"{min(reg.values()):.1%}–{max(reg.values()):.1%}", "growth_split per region", "test_region_northeast_2024 · HW7 region rows"),
    ("$48.7 million fees", m.money(m.total_fees(y)), "total_fees", "test_firm_kpis_2024"),
    ("45.5 basis points fee rate", m.bps(m.effective_fee_rate_bps(y)), "effective_fee_rate_bps", "test_firm_kpis_2024"),
], columns=["Number in the summary", "Value from metrics.py now", "Metric function", "Test / reconciliation row"])
st.markdown("**Audit table** — each number → the function that computes it → the test or reconciliation row that "
            "checks it. The middle column is recomputed live, so a data change would show up here.")
st.dataframe(audit, hide_index=True, width="stretch", height=38 + 35 * len(audit))
