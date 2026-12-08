"""Load the Wildcat Capital Clean CSVs and build the aggregated tables the app uses.

No Streamlit code here: `streamlit_app.py` wraps these functions in `@st.cache_data`,
so the raw facts are read once per session and the pages only see the aggregates.
"""
from pathlib import Path

import pandas as pd

# data.py sits in hw08/wildcat/, so the CSVs are one folder up: hw08/data/wildcat/
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

TABLES = {
    "dim_advisor": [],
    "dim_client": ["client_since"],
    "dim_benchmark": [],
    "fact_portfolio_snapshot": ["snapshot_date"],
    "fact_fees": ["fee_date"],
    "fact_transactions": ["txn_date"],
}


def load_tables(data_dir: Path = DATA_DIR) -> dict[str, pd.DataFrame]:
    """Read the six Clean CSVs into a dict of DataFrames keyed by table name."""
    return {name: pd.read_csv(data_dir / f"{name}.csv", parse_dates=dates) for name, dates in TABLES.items()}


def _month(s: pd.Series) -> pd.Series:
    """First day of the month for each date (the snapshot grain)."""
    return s.dt.to_period("M").dt.to_timestamp()


def build_monthly(t: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Month x client tier x advisor table (4,500 rows): balances, flows, fees and the alpha parts.

    Grain rules (same as the Power BI model):
    - client tier comes from dim_client; advisor (and so region) from the fact row's advisor_id
    - aum / clients are balances for that month: never add them across months
    - deposits, withdrawals, net_flows, fees, aum_basis are flows: sum them over months
    - alpha_num = sum(aum x active_alpha_ytd), alpha_den = sum(aum), non-suspect rows only
    """
    tier = t["dim_client"].set_index("client_id")["client_tier"]
    keys = ["month", "client_tier", "advisor_id"]

    snap = t["fact_portfolio_snapshot"].assign(month=lambda d: _month(d.snapshot_date))
    snap["client_tier"] = snap.client_id.map(tier)
    ok = snap[snap.is_return_suspect == 0]
    bal = snap.groupby(keys).agg(aum=("aum", "sum"), clients=("client_id", "nunique"))
    alpha = (ok.assign(alpha_num=ok.aum * ok.active_alpha_ytd)
               .groupby(keys).agg(alpha_num=("alpha_num", "sum"), alpha_den=("aum", "sum")))

    fees = t["fact_fees"].assign(month=lambda d: _month(d.fee_date))
    fees["client_tier"] = fees.client_id.map(tier)
    fee = fees.groupby(keys).agg(fees=("amount", "sum"), aum_basis=("aum_basis", "sum"))

    tx = t["fact_transactions"]
    tx = tx[tx.txn_type.isin(["Deposit", "Withdrawal"])].assign(month=lambda d: _month(d.txn_date))
    tx["client_tier"] = tx.client_id.map(tier)
    flow = tx.pivot_table(index=keys, columns="txn_type", values="amount", aggfunc="sum")
    flow = flow.rename(columns={"Deposit": "deposits", "Withdrawal": "withdrawals"})

    # full grid: every month x tier x advisor, so an empty group is a zero row, not a missing one
    grid = pd.MultiIndex.from_product(
        [sorted(snap.month.unique()), sorted(tier.unique()), sorted(t["dim_advisor"].advisor_id)], names=keys)
    m = pd.concat([bal, alpha, fee, flow], axis=1).reindex(grid).fillna(0).reset_index()
    m["net_flows"] = m.deposits - m.withdrawals
    m["clients"] = m.clients.astype(int)
    m["year"] = m.month.dt.year
    adv = t["dim_advisor"].assign(advisor=lambda d: d.first_name + " " + d.last_name)
    m = m.merge(adv[["advisor_id", "advisor", "region"]], on="advisor_id", how="left")
    cols = ["month", "year", "client_tier", "advisor_id", "advisor", "region", "aum", "clients",
            "deposits", "withdrawals", "net_flows", "fees", "aum_basis", "alpha_num", "alpha_den"]
    return m[cols]


def client_snapshots(t: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Client-month rows with name, tier, risk profile, advisor, region and benchmark name."""
    c = t["dim_client"].assign(client=lambda d: d.first_name + " " + d.last_name + " (" + d.client_id.astype(str) + ")")
    adv = t["dim_advisor"].assign(advisor=lambda d: d.first_name + " " + d.last_name)
    bm = t["dim_benchmark"].rename(columns={"name": "benchmark"})
    s = t["fact_portfolio_snapshot"].assign(month=lambda d: _month(d.snapshot_date))
    s = (s.merge(c[["client_id", "client", "client_tier", "risk_profile"]], on="client_id", how="left")
          .merge(adv[["advisor_id", "advisor", "region"]], on="advisor_id", how="left")
          .merge(bm[["benchmark_id", "benchmark"]], on="benchmark_id", how="left"))
    cols = ["month", "year", "client_id", "client", "client_tier", "risk_profile", "advisor_id", "advisor",
            "region", "benchmark", "aum", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd",
            "is_return_suspect"]
    return s[cols]
