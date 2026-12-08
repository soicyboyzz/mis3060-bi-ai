"""Growth Overview: the Assignment 7 'Growth Drivers' page rebuilt in Streamlit.

Question: where did this year's AUM growth come from, markets or new money, and which segments drove it?
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m
from wildcat.ui import ACCENT, MUTED, ctx, filter_caption, stop_if_empty, style

c = ctx()
f, seg, ydf = c["filters"], c["segment"], c["year_df"]

st.title("Growth Overview")
filter_caption()
stop_if_empty(ydf)

g = m.growth_split(seg, f.year)
first_year = pd.isna(g["ending_aum_ly"])

# ---- insight headline (the Assignment 7 'Title Bridge' measure, in Python) ----
if first_year:
    headline = f"{f.year} is the first year in the data: there is no prior year to compare"
elif g["aum_change"] >= 0 and g["market_change"] >= 0 and g["market_change"] >= g["net_flows"]:
    share = m._div(g["market_change"], g["aum_change"])
    headline = (f"Markets drove {share:.0%} of {f.year} AUM growth; "
                f"net flows added only {m.money(g['net_flows'])}")
elif g["aum_change"] >= 0 and g["market_change"] >= 0:
    share = m._div(g["net_flows"], g["aum_change"])
    headline = (f"New money drove {share:.0%} of {f.year} AUM growth: net flows added {m.money(g['net_flows'])}, "
                f"markets {m.money(g['market_change'])}")
elif g["aum_change"] >= 0:
    headline = f"Net flows of {m.money(g['net_flows'])} offset a market loss in {f.year}"
else:
    headline = (f"Markets cut AUM by {m.money(-g['market_change'], 2)} in {f.year}; "
                f"net flows added {m.money(g['net_flows'])}")
st.subheader(headline)

# ---- KPI cards ----
k1, k2, k3, k4 = st.columns(4)
k1.metric("Ending AUM", m.money(g["ending_aum"], 2),
          delta=None if first_year else f"{m.pct(g['aum_yoy'], signed=True)} vs {f.year - 1}",
          help="AUM at the last month of the year (a balance, not summed across months).", border=True)
k2.metric("Net Flows", m.money(g["net_flows"]),
          help="Deposits − Withdrawals over the year. Dividends, buys and sells are excluded.", border=True)
k3.metric("Market Change", m.money(g["market_change"], 2),
          help="(Ending AUM − Ending AUM LY) − Net Flows. A residual: see the caveat below.", border=True)
k4.metric("Organic Growth Rate", m.pct(g["organic_growth"], 2),
          help="Net Flows ÷ Ending AUM LY.", border=True)
st.caption("**Market Change caveat:** Market Change is a residual, not a measured return. It is whatever net "
           "flows do not explain, so it includes investment performance plus fees, dividends and other cash effects.")

if first_year:
    st.info(f"{f.year} has no prior year, so the growth split (and Market Change) is not available. "
            "Pick 2021–2024 in the sidebar to see where growth came from.", icon=":material/info:")
else:
    # ---- waterfall: prior-year AUM -> net flows -> market change -> ending AUM ----
    st.markdown(f"#### Net flows added {m.pct(g['organic_growth'])} to opening AUM; "
                f"markets added {m.pct(g['market_change_rate'])}")
    steps = [f"AUM Dec {f.year - 1}", "Net flows", "Market change", f"AUM Dec {f.year}"]
    ly, fl, mk, end = g["ending_aum_ly"], g["net_flows"], g["market_change"], g["ending_aum"]
    bases = [0, ly, ly + fl, 0]
    heights = [ly, fl, mk, end]
    colors = [MUTED, ACCENT, MUTED, MUTED]
    fig = go.Figure(go.Bar(x=steps, y=[h / 1e9 for h in heights], base=[b / 1e9 for b in bases],
                           marker_color=colors, text=[m.money(h, 2) for h in heights], textposition="outside",
                           cliponaxis=False, hovertemplate="%{x}: %{text}<extra></extra>"))
    fig.update_yaxes(title="AUM ($B)", rangemode="tozero", tickprefix="$", ticksuffix="B")
    st.plotly_chart(style(fig, 380), width="stretch")

    # ---- the same split by tier and by region ----
    def split_by(col: str) -> pd.DataFrame:
        rows = []
        for member, part in seg.groupby(col):
            s = m.growth_split(part, f.year)
            if not pd.isna(s["ending_aum"]):
                rows.append({col: member, "Net flows": s["organic_growth"] * 100,
                             "Market change": s["market_change_rate"] * 100, "YoY": s["aum_yoy"] * 100,
                             "flows $": s["net_flows"], "market $": s["market_change"]})
        return pd.DataFrame(rows).sort_values("YoY")

    def split_chart(df: pd.DataFrame, col: str) -> go.Figure:
        fig = go.Figure()
        for name, color in (("Net flows", ACCENT), ("Market change", MUTED)):
            dollars = df["flows $" if name == "Net flows" else "market $"]
            fig.add_bar(y=df[col], x=df[name], name=f"{name} (pts)", orientation="h", marker_color=color,
                        customdata=[m.money(d) for d in dollars],
                        hovertemplate="%{y}: %{x:.1f} pts (%{customdata})<extra>" + name + "</extra>")
        fig.add_scatter(y=df[col], x=df["YoY"], mode="text", text=[f"  {v:+.1f}%" for v in df["YoY"]],
                        textposition="middle right", showlegend=False, hoverinfo="skip")
        fig.update_layout(barmode="relative")
        lo = min(0.0, (df["Net flows"].clip(upper=0) + df["Market change"].clip(upper=0)).min())
        hi = max(0.0, df["YoY"].max(), (df["Net flows"].clip(lower=0) + df["Market change"].clip(lower=0)).max())
        span = hi - lo
        fig.update_xaxes(title="Contribution to AUM growth (percentage points)", zeroline=True,
                         zerolinecolor="#888", ticksuffix=" pts", range=[lo - 0.05 * span * (lo < 0), hi + 0.22 * span])
        return style(fig, 120 + 48 * len(df))

    tier_df, region_df = split_by("client_tier"), split_by("region")
    left, right = st.columns(2)
    with left:
        top = tier_df.sort_values("Net flows").iloc[-1]
        st.markdown(f"#### {top['client_tier']} gets the most from new money: "
                    f"{top['Net flows']:.1f} of its {top['YoY']:.1f} points")
        st.plotly_chart(split_chart(tier_df, "client_tier"), width="stretch")
    with right:
        lo, hi = region_df["YoY"].min(), region_df["YoY"].max()
        st.markdown(f"#### Regions grew {lo:.1f}% to {hi:.1f}%; flows added at most "
                    f"{region_df['Net flows'].max():.1f} points")
        st.plotly_chart(split_chart(region_df, "region"), width="stretch")
    st.caption("Bars are sorted by total AUM growth (label at the end of each bar). "
               "Blue = net new money; grey = market change.")

# ---- AUM trend (balances per month; the selected year highlighted) ----
trend = seg.groupby("month", as_index=False)["aum"].sum()
start, last = trend.iloc[0], trend[trend["month"].dt.year == f.year].iloc[-1]
st.markdown(f"#### AUM moved from {m.money(start['aum'], 2)} in {start['month']:%b %Y} "
            f"to {m.money(last['aum'], 2)} in {last['month']:%b %Y}")
fig = go.Figure(go.Scatter(x=trend["month"], y=trend["aum"] / 1e9, mode="lines", line=dict(color=ACCENT, width=3),
                           hovertemplate="%{x|%b %Y}: $%{y:.2f}B<extra></extra>"))
fig.add_vrect(x0=f"{f.year}-01-01", x1=f"{f.year}-12-01", fillcolor=ACCENT, opacity=0.08, line_width=0,
              annotation_text=str(f.year), annotation_position="top left")
fig.update_yaxes(title="Month-end AUM ($B)", rangemode="tozero", tickprefix="$", ticksuffix="B")
st.plotly_chart(style(fig, 320), width="stretch")
st.caption("Each point is that month's balance. Balances are never added across months.")
