"""HW7 Part A.5 - build data/growth_extract.csv for prototyping the growth split.

Grain: one row per year x client tier x region (5 x 3 x 5 = 75 rows).

Source: the same eight Clean CSVs that the HW6 reconciliation script reads
(hw06/data/), not Power BI. The pandas logic copies the Power BI model:

  * tier   = dim_client[client_tier], reached through fact.client_id -> dim_client
  * region = dim_advisor[region], reached through fact.advisor_id -> dim_advisor
             (the model relates every fact table to dim_advisor on advisor_id,
             not through dim_client)
  * ending_aum    = SUM(aum) on the December snapshot of the year
                    (snapshots are dated the 1st, so this is YYYY-12-01; it is
                    what [Ending AUM] = LASTNONBLANK(...) returns for a year)
  * ending_aum_ly = the same group's ending_aum one year earlier
                    ([Ending AUM LY], SAMEPERIODLASTYEAR); blank for 2020
  * net_flows     = Deposits - Withdrawals summed over the calendar year
                    ([Net Flows]; withdrawals are stored as positive amounts;
                    post-departure transactions are kept, as in the measure)
  * market_change = ending_aum - ending_aum_ly - net_flows; blank for 2020

Run from anywhere:  python hw07/scripts/00_make_extract.py
"""
import sys
from pathlib import Path

import pandas as pd

HW = Path(__file__).resolve().parent.parent
SOURCE = HW.parent / "hw06" / "data"          # the files the HW6 script reads
OUT = HW / "data" / "growth_extract.csv"

COLUMNS = ["year", "client_tier", "region", "ending_aum", "ending_aum_ly", "net_flows", "market_change"]


def read(name, dates=()):
    return pd.read_csv(SOURCE / f"{name}.csv", parse_dates=list(dates), dtype={"zip_code": str})


def main():
    client = read("dim_client")[["client_id", "client_tier"]]
    advisor = read("dim_advisor")[["advisor_id", "region"]]
    snap = read("fact_portfolio_snapshot", ["snapshot_date"])
    tx = read("fact_transactions", ["txn_date"])
    years = sorted(read("dim_date")["year"].unique())

    # Every fact row must find its client and advisor, or it would drop out of a group silently.
    for name, df in [("fact_portfolio_snapshot", snap), ("fact_transactions", tx)]:
        orphans = (~df.client_id.isin(client.client_id)).sum() + (~df.advisor_id.isin(advisor.advisor_id)).sum()
        if orphans:
            raise SystemExit(f"{name}: {orphans} rows with no matching client or advisor")

    # The full grid, so a group with no rows still appears (with blanks) instead of vanishing.
    grid = pd.MultiIndex.from_product(
        [years, sorted(client.client_tier.unique()), sorted(advisor.region.unique())],
        names=["year", "client_tier", "region"]).to_frame(index=False)

    # ---- ending_aum: balance on the December snapshot of each year (never summed across months)
    snap = snap.merge(client, on="client_id").merge(advisor, on="advisor_id")
    snap["year"] = snap.snapshot_date.dt.year
    december = snap[snap.snapshot_date.dt.month == 12]
    if december.groupby("year").snapshot_date.nunique().max() != 1:
        raise SystemExit("more than one December snapshot date in a year")
    ending = december.groupby(["year", "client_tier", "region"], as_index=False).aum.sum() \
        .rename(columns={"aum": "ending_aum"})

    # ---- net_flows: deposits minus withdrawals summed over the calendar year
    flows = tx[tx.txn_type.isin(["Deposit", "Withdrawal"])].merge(client, on="client_id").merge(advisor, on="advisor_id")
    flows["year"] = flows.txn_date.dt.year
    flows["signed"] = flows.amount.where(flows.txn_type == "Deposit", -flows.amount)
    net = flows.groupby(["year", "client_tier", "region"], as_index=False).signed.sum() \
        .rename(columns={"signed": "net_flows"})

    # A group with no December snapshot or no flows stays blank, as [Ending AUM] / [Net Flows] return BLANK.
    out = grid.merge(ending, how="left").merge(net, how="left")

    # [Ending AUM] takes each group's own last snapshot in the year (LASTNONBLANK). The assignment
    # says "December"; make sure the two agree for every group that has rows.
    group_last = snap.groupby(["year", "client_tier", "region"]).snapshot_date.max()
    if (group_last.dt.month != 12).any():
        raise SystemExit("a group's last snapshot in a year is not December; LASTNONBLANK would differ")

    # ---- ending_aum_ly: the same tier x region one year earlier (blank for the first year)
    prior = out[["year", "client_tier", "region", "ending_aum"]].copy()
    prior["year"] += 1
    out = out.merge(prior.rename(columns={"ending_aum": "ending_aum_ly"}), how="left")
    out.loc[out.year == min(years), "ending_aum_ly"] = pd.NA

    out["market_change"] = out.ending_aum - out.ending_aum_ly - out.net_flows

    out = out[COLUMNS].sort_values(["year", "client_tier", "region"]).reset_index(drop=True)

    # ---- checks (on unrounded values, so rounding cannot trip the tolerance)
    assert len(out) == len(years) * client.client_tier.nunique() * advisor.region.nunique(), "grain is not year x tier x region"
    assert not out.duplicated(["year", "client_tier", "region"]).any()
    firm_dec = december.groupby("year").aum.sum()
    assert (out.groupby("year").ending_aum.sum() - firm_dec).abs().max() < 0.05, "groups do not add up to the firm balance"
    firm_net = flows.groupby("year").signed.sum()
    assert (out.groupby("year").net_flows.sum() - firm_net).abs().max() < 0.05, "groups do not add up to firm net flows"

    for c in ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]:
        out[c] = out[c].round(2)
    OUT.parent.mkdir(exist_ok=True)
    out.to_csv(OUT, index=False)

    y = max(years)
    last = out[out.year == y]
    print(f"{len(out)} rows -> {OUT}")
    print(f"{y} firm: ending_aum {last.ending_aum.sum():,.2f} | ending_aum_ly {last.ending_aum_ly.sum():,.2f} | "
          f"net_flows {last.net_flows.sum():,.2f} | market_change {last.market_change.sum():,.2f}")
    print(f"blank ending_aum rows: {out.ending_aum.isna().sum()}  (groups with no December snapshot)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
