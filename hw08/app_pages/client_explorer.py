"""Client Explorer: extends the Assignment 7 top-10 table to every client, with a download and a detail view.

Question: which clients fit a profile, and is one client's portfolio beating its benchmark?
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m
from wildcat.ui import ACCENT, MUTED, ctx, filter_caption, style

c = ctx()
f, clients = c["filters"], c["clients"]

st.title("Client Explorer")

# client list = balances at the LAST month of the selected year (a balance, not a sum). Using each client's
# own last month would keep a stale balance for clients who left mid-year (the HW6 top-10 trap).
yr = clients[clients["year"] == f.year]
book = yr[yr["month"] == yr["month"].max()]

# ---- page-specific filters (kept with key= so they survive a page switch) ----
risk_all = sorted(clients["risk_profile"].dropna().unique())
p1, p2, p3 = st.columns([2, 2, 1])
risk = p1.multiselect("Risk profile", risk_all, default=risk_all, key="ce_risk")
# fixed range (all clients, all years) so the saved slider value stays valid when the sidebar changes
hi = float(c["clients_all"]["aum"].max() / 1e6)
lo_hi = p2.slider("Year-end AUM ($M)", 0.0, round(hi + 0.5, 1), (0.0, round(hi + 0.5, 1)), step=0.5,
                  key="ce_aum")
excl = p3.checkbox("Exclude suspect returns", value=True, key="ce_suspect",
                   help="Drops clients whose year-end return is flagged is_return_suspect = 1.")

view = book[book["risk_profile"].isin(risk) & book["aum"].between(lo_hi[0] * 1e6, lo_hi[1] * 1e6)]
if excl:
    view = view[view["is_return_suspect"] == 0]

filter_caption(f"Risk: {'all' if len(risk) == len(risk_all) else ', '.join(risk) or 'none'} · "
               f"AUM ${lo_hi[0]:,.1f}M–${lo_hi[1]:,.1f}M · suspect returns {'excluded' if excl else 'included'}")
if view.empty:
    st.warning("No clients match these filters. Widen the sidebar or page filters.", icon=":material/filter_alt_off:")
    st.stop()

beat = (view["active_alpha_ytd"] > 0).mean()
st.subheader(f"{len(view):,} clients hold {m.money(view['aum'].sum(), 2)}; "
             f"{beat:.0%} beat their benchmark year to date")

table = (view.sort_values("aum", ascending=False)
             .assign(aum_m=lambda d: d.aum / 1e6, ret=lambda d: d.return_ytd * 100,
                     bench=lambda d: d.benchmark_return_ytd * 100, alpha=lambda d: d.active_alpha_ytd * 100,
                     suspect=lambda d: d.is_return_suspect.astype(bool))
             [["client", "client_tier", "risk_profile", "advisor", "region", "benchmark",
               "aum_m", "ret", "bench", "alpha", "suspect"]])
st.dataframe(table, hide_index=True, width="stretch", height=420, column_config={
    "client": "Client", "client_tier": "Tier", "risk_profile": "Risk profile", "advisor": "Advisor",
    "region": "Region", "benchmark": "Benchmark",
    "aum_m": st.column_config.NumberColumn("Year-end AUM", format="$%.2fM"),
    "ret": st.column_config.NumberColumn("Return YTD", format="%+.2f%%"),
    "bench": st.column_config.NumberColumn("Benchmark YTD", format="%+.2f%%"),
    "alpha": st.column_config.NumberColumn("Alpha YTD", format="%+.2f%%"),
    "suspect": st.column_config.CheckboxColumn("Suspect return"),
})

export = view.drop(columns=["month"]).assign(as_of=view["month"].dt.strftime("%Y-%m-%d"))
st.download_button("Download this client list (CSV)", export.to_csv(index=False).encode("utf-8"),
                   file_name=f"wildcat_clients_{f.year}.csv", mime="text/csv", icon=":material/download:")

# ---- detail view: one client, return vs benchmark through the year ----
st.divider()
options = table["client"].tolist()
pick = st.selectbox("Client detail", options, key="ce_client") if options else None
if pick not in options:   # the saved choice was filtered out: fall back to the largest client
    pick = options[0]
one = yr[yr["client"] == pick].sort_values("month")
last = one.iloc[-1]
gap = last["return_ytd"] - last["benchmark_return_ytd"]
verb = "beat" if gap >= 0 else "trailed"
st.subheader(f"{pick} {verb} the {last['benchmark']} by {abs(gap) * 100:.2f} pts year to date "
             f"({last['month']:%b %Y})")

d1, d2, d3, d4 = st.columns(4)
d1.metric("AUM", m.money(last["aum"], 2), border=True)
d2.metric("Return YTD", m.pct(last["return_ytd"], 2, signed=True), border=True)
d3.metric("Benchmark YTD", m.pct(last["benchmark_return_ytd"], 2, signed=True), help=last["benchmark"], border=True)
d4.metric("Active alpha YTD", m.pct(last["active_alpha_ytd"], 2, signed=True),
          delta="suspect return" if last["is_return_suspect"] else None, delta_color="off", border=True)
st.caption(f"{last['client_tier']} · {last['risk_profile']} · advisor {last['advisor']} ({last['region']})")

fig = go.Figure()
fig.add_scatter(x=one["month"], y=one["benchmark_return_ytd"] * 100, name=f"Benchmark: {last['benchmark']}",
                mode="lines", line=dict(color=MUTED, width=3, dash="dot"),
                hovertemplate="%{x|%b %Y}: %{y:+.2f}%<extra>Benchmark</extra>")
fig.add_scatter(x=one["month"], y=one["return_ytd"] * 100, name="Client return", mode="lines+markers",
                line=dict(color=ACCENT, width=3), hovertemplate="%{x|%b %Y}: %{y:+.2f}%<extra>Client</extra>")
sus = one[one["is_return_suspect"] == 1]
if not sus.empty:
    fig.add_scatter(x=sus["month"], y=sus["return_ytd"] * 100, mode="markers", name="Suspect return",
                    marker=dict(symbol="x", size=12, color="#B35900"))
fig.update_yaxes(title="Year-to-date return (%)", ticksuffix="%", zeroline=True, zerolinecolor="#888")
st.plotly_chart(style(fig, 360), width="stretch")
if not sus.empty:
    st.caption(f"{len(sus)} month(s) flagged as suspect returns (×). Firm-level alpha excludes these rows.")
