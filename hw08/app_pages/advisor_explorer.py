"""Advisor Explorer: extends Assignment 7 with an advisor scorecard and a one-advisor drill-down.

Question: which advisors price below the firm, and how is one advisor's book doing?
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m
from wildcat.ui import ACCENT, MUTED, ctx, filter_caption, stop_if_empty, style

GAP_FLAG_BPS = 2.0   # an advisor more than 2 bps from the firm's fee rate is flagged (2024 gaps run -3.4 to +8.2)

c = ctx()
f, seg, ydf, clients = c["filters"], c["segment"], c["year_df"], c["clients"]

st.title("Advisor Explorer")
filter_caption(f"fee-rate flag: more than {GAP_FLAG_BPS:.0f} bps from the firm")
stop_if_empty(ydf)

firm_rate = m.effective_fee_rate_bps(ydf)

# ---- scorecard: one row per advisor, same filters ----
rows = []
for (adv_id, adv, region), part in seg.groupby(["advisor_id", "advisor", "region"]):
    yr = part[part["year"] == f.year]
    n_clients = m.ending_clients(yr)
    if pd.isna(n_clients) or n_clients == 0:   # no book in this year / filter
        continue
    g = m.growth_split(part, f.year)
    rate = m.effective_fee_rate_bps(yr)
    gap = rate - firm_rate
    flag = "Below firm" if gap < -GAP_FLAG_BPS else "Above firm" if gap > GAP_FLAG_BPS else "In line"
    rows.append({"advisor_id": adv_id, "Advisor": adv, "Region": region,
                 "Ending AUM ($M)": g["ending_aum"] / 1e6, "Clients": m.ending_clients(yr),
                 "AUM YoY": g["aum_yoy"] * 100, "Net flows ($M)": g["net_flows"] / 1e6,
                 "Fee rate (bps)": rate, "Gap vs firm (bps)": gap, "Flag": flag})
score = pd.DataFrame(rows).sort_values("Ending AUM ($M)", ascending=False)

below, above = (score["Flag"] == "Below firm").sum(), (score["Flag"] == "Above firm").sum()
st.subheader(f"{below} of {len(score)} advisors price more than {GAP_FLAG_BPS:.0f} bps below the firm's "
             f"{firm_rate:.1f} bps effective fee rate; {above} price more than {GAP_FLAG_BPS:.0f} bps above")
st.caption("Gap vs firm = advisor's effective fee rate − the firm's, under the same filters. Part of a gap is mix: "
           "books heavy in UHNW clients pay lower rates than Retail-heavy books. Filter to one tier to compare like with like.")
st.dataframe(
    score.drop(columns="advisor_id"), hide_index=True, width="stretch", height=min(38 + 35 * len(score), 600),
    column_config={
        "Ending AUM ($M)": st.column_config.ProgressColumn(
            "Ending AUM", format="$%.1fM", min_value=0, max_value=float(score["Ending AUM ($M)"].max())),
        "Clients": st.column_config.NumberColumn(format="%d"),
        "AUM YoY": st.column_config.NumberColumn("AUM YoY", format="%+.1f%%"),
        "Net flows ($M)": st.column_config.NumberColumn("Net flows ($M)", format="%+.1f",
                                                        help="Deposits − Withdrawals, $ millions (sign first)"),
        "Fee rate (bps)": st.column_config.NumberColumn("Fee rate", format="%.1f bps",
                                                        help="Effective fee rate: fees × 12 × 10,000 ÷ fee AUM basis"),
        "Gap vs firm (bps)": st.column_config.NumberColumn("Gap vs firm", format="%+.1f bps",
                                                           help=f"Advisor fee rate − firm fee rate ({firm_rate:.1f} bps)"),
        "Flag": st.column_config.TextColumn("Flag", help=f"More than {GAP_FLAG_BPS:.0f} bps from the firm"),
    })

# gap chart: sorted, from zero, flagged advisors in the accent colour
gap_df = score.sort_values("Gap vs firm (bps)")
fig = go.Figure(go.Bar(
    y=gap_df["Advisor"], x=gap_df["Gap vs firm (bps)"], orientation="h",
    marker_color=[ACCENT if fl != "In line" else MUTED for fl in gap_df["Flag"]],
    text=[f"{v:+.1f}" for v in gap_df["Gap vs firm (bps)"]], textposition="outside", cliponaxis=False,
    hovertemplate="%{y}: %{x:+.1f} bps vs firm<extra></extra>"))
fig.update_xaxes(title="Fee rate gap vs firm (bps)", zeroline=True, zerolinecolor="#888")
with st.expander("Fee-rate gap by advisor (blue = flagged)", expanded=False):
    st.plotly_chart(style(fig, 120 + 22 * len(gap_df)), width="stretch")

# ---- drill-down into one advisor ----
st.divider()
names = score["Advisor"].tolist()
pick = st.selectbox("Drill into an advisor", names, key="advisor_pick")
row = score[score["Advisor"] == pick].iloc[0]
part = seg[seg["advisor_id"] == row["advisor_id"]]
yr = part[part["year"] == f.year]
g = m.growth_split(part, f.year)
alpha = m.weighted_alpha(yr)

st.subheader(f"{pick} ({row['Region']}): {m.money(g['ending_aum'], 2)} across {int(row['Clients'])} clients, "
             f"fee rate {row['Gap vs firm (bps)']:+.1f} bps vs firm")
a1, a2, a3, a4, a5 = st.columns(5)
a1.metric("Ending AUM", m.money(g["ending_aum"], 2),
          delta=None if pd.isna(g["aum_yoy"]) else f"{m.pct(g['aum_yoy'], signed=True)} YoY", border=True)
a2.metric("Ending clients", f"{int(row['Clients']):,}", border=True)
a3.metric("Net flows", m.money(g["net_flows"]), border=True)
a4.metric("Fee rate", m.bps(row["Fee rate (bps)"]),
          delta=f"{row['Gap vs firm (bps)']:+.1f} bps vs firm", delta_color="off", border=True)
a5.metric("AUM-weighted alpha", m.pct(alpha, 2, signed=True), delta=m.alpha_signal(alpha), delta_color="off",
          help="Suspect returns excluded. Outperforming ≥ +2%, Lagging ≤ −2%.", border=True)

left, right = st.columns([3, 2])
with left:
    trend = part.groupby("month", as_index=False)["aum"].sum()
    st.markdown(f"##### {pick}'s month-end AUM, all years")
    fig = go.Figure(go.Scatter(x=trend["month"], y=trend["aum"] / 1e6, mode="lines", line=dict(color=ACCENT, width=3),
                               hovertemplate="%{x|%b %Y}: $%{y:,.1f}M<extra></extra>"))
    fig.add_vrect(x0=f"{f.year}-01-01", x1=f"{f.year}-12-01", fillcolor=ACCENT, opacity=0.08, line_width=0)
    fig.update_yaxes(title="AUM ($M)", rangemode="tozero", tickprefix="$", ticksuffix="M")
    st.plotly_chart(style(fig, 340), width="stretch")
with right:
    cl = clients[(clients["advisor_id"] == row["advisor_id"]) & (clients["year"] == f.year)]
    cl = cl[cl["month"] == cl["month"].max()].nlargest(10, "aum")
    share = m._div(cl["aum"].sum(), g["ending_aum"])
    st.markdown(f"##### Top 10 clients hold {m.pct(share)} of the book")
    st.dataframe(
        cl[["client", "client_tier", "aum", "active_alpha_ytd"]].assign(aum=lambda d: d.aum / 1e6,
                                                                         active_alpha_ytd=lambda d: d.active_alpha_ytd * 100),
        hide_index=True, width="stretch",
        column_config={"client": "Client", "client_tier": "Tier",
                       "aum": st.column_config.NumberColumn("AUM", format="$%.1fM"),
                       "active_alpha_ytd": st.column_config.NumberColumn("Alpha YTD", format="%+.2f%%")})
