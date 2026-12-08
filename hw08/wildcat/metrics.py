"""KPI functions for the Wildcat app. Plain pandas: no Streamlit code in this file.

Each function takes an already-filtered slice of the monthly table from `wildcat.data.build_monthly`
(or of `client_snapshots` where stated) and returns one number. They mirror the Assignment 6 DAX
measures behind the Assignment 7 report:

- balances (aum, clients) are read at the LAST month in the slice, never summed across months
- flows (net flows, fees) are summed over the slice
- rates are recomputed from sums, never averaged
- the first year (2020) has no prior year: LY-based values are NaN, not zero
"""
import math

import numpy as np
import pandas as pd

ALPHA_OUTPERFORM = 0.02   # alpha >= +2.00% -> "Outperforming"
ALPHA_LAG = -0.02         # alpha <= -2.00% -> "Lagging"; in between -> "In line"


def _div(a: float, b: float) -> float:
    """a / b, or NaN when b is 0 or missing (DAX DIVIDE returns BLANK)."""
    return np.nan if b == 0 or pd.isna(b) or pd.isna(a) else a / b


def _last(df: pd.DataFrame) -> pd.DataFrame:
    """Rows of the last month in the slice that has any holdings (DAX LASTNONBLANK)."""
    held = df[df["clients"] > 0]
    return held[held["month"] == held["month"].max()] if not held.empty else held


def ending_aum(df: pd.DataFrame) -> float:
    """Ending AUM: sum of aum at the last month in the slice (a balance, never summed across months)."""
    last = _last(df)
    return np.nan if last.empty else float(last["aum"].sum())


def ending_clients(df: pd.DataFrame) -> float:
    """Ending Clients: number of clients holding assets at the last month in the slice."""
    last = _last(df)
    return np.nan if last.empty else float(last["clients"].sum())


def total_fees(df: pd.DataFrame) -> float:
    """Total Fees: sum of fee amounts over the slice (a flow)."""
    return float(df["fees"].sum())


def net_flows(df: pd.DataFrame) -> float:
    """Net Flows: Deposits minus Withdrawals summed over the slice (dividends, buys, sells excluded)."""
    return float(df["deposits"].sum() - df["withdrawals"].sum())


def effective_fee_rate_bps(df: pd.DataFrame) -> float:
    """Effective Fee Rate (bps): fees x 12 x 10,000 / sum of the fee rows' aum_basis."""
    return _div(df["fees"].sum() * 12 * 10_000, df["aum_basis"].sum())


def fee_yield_bps(df: pd.DataFrame) -> float:
    """Fee Yield (bps): fees x 12 x 10,000 / sum of monthly AUM over the slice."""
    return _div(df["fees"].sum() * 12 * 10_000, df["aum"].sum())


def avg_aum_per_client(df: pd.DataFrame) -> float:
    """Avg AUM per Client: Ending AUM / Ending Clients."""
    return _div(ending_aum(df), ending_clients(df))


def weighted_alpha(df: pd.DataFrame) -> float:
    """AUM-Weighted Alpha: alpha_num / alpha_den at the last month (suspect returns excluded)."""
    last = _last(df)
    return np.nan if last.empty else _div(last["alpha_num"].sum(), last["alpha_den"].sum())


def alpha_signal(alpha: float) -> str:
    """Alpha Signal: Outperforming if alpha >= +2%, Lagging if <= -2%, else In line (n/a if missing)."""
    if alpha is None or pd.isna(alpha):
        return "n/a"
    if alpha >= ALPHA_OUTPERFORM:
        return "Outperforming"
    if alpha <= ALPHA_LAG:
        return "Lagging"
    return "In line"


def growth_split(df: pd.DataFrame, year: int) -> dict[str, float]:
    """Growth split for `year`: Ending AUM, LY, YoY %, Net Flows, Market Change, Organic and Market rates.

    `df` must hold all years for the segment (only the segment filters applied), because
    Ending AUM LY comes from year - 1. Market Change = (Ending AUM - Ending AUM LY) - Net Flows.
    With no prior year (2020) the LY-based values are NaN, not zero.
    """
    cur = df[df["year"] == year]
    end = ending_aum(cur)
    ly = ending_aum(df[df["year"] == year - 1])
    flows = net_flows(cur)
    change = end - ly if not pd.isna(ly) else np.nan
    market = change - flows if not pd.isna(change) else np.nan
    return {
        "ending_aum": end,
        "ending_aum_ly": ly,
        "aum_change": change,
        "aum_yoy": _div(change, ly),
        "net_flows": flows,
        "market_change": market,
        "organic_growth": _div(flows, ly),
        "market_change_rate": _div(market, ly),
    }


def money(x: float, decimals: int = 1) -> str:
    """Format dollars as $1.2B / $3.4M / $5.6K with the sign first (-$1.2M); NaN -> 'n/a'."""
    if x is None or (isinstance(x, float) and math.isnan(x)) or pd.isna(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    a = abs(x)
    for div, unit in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if a >= div:
            return f"{sign}${a / div:,.{decimals}f}{unit}"
    return f"{sign}${a:,.0f}"


def pct(x: float, decimals: int = 1, signed: bool = False) -> str:
    """Format a ratio as a percent (0.196 -> 19.6%); NaN -> 'n/a'."""
    if x is None or pd.isna(x):
        return "n/a"
    return f"{x:+.{decimals}%}" if signed else f"{x:.{decimals}%}"


def bps(x: float, decimals: int = 1) -> str:
    """Format a basis-point value (45.53 -> 45.5 bps); NaN -> 'n/a'."""
    return "n/a" if x is None or pd.isna(x) else f"{x:,.{decimals}f} bps"
