"""HW7 Part D - reconcile the dashboard's numbers to an independent pandas calculation.

Extends the HW6 reconciliation (hw06/scripts/01_reconcile_measures.py):

1. Recomputes, in pandas, from the same Clean CSVs (hw06/data/), for 2024:
     * every Page 1 card at the firm level, plus Ending AUM LY, AUM YoY % and
       Market Change Rate (the pieces of the flows/market split);
     * the flows/market split for each client tier and each region;
     * the Page 2 cards for one tier (UHNW).
2. Reads the Power BI numbers from reports/powerbi_values.csv (measure, slice, value),
   exported by scripts/04_export_powerbi_values.ps1.
3. Writes reports/kpi_reconciliation.csv with the HW6 columns
   measure, slice, powerbi_value, pandas_value, abs_diff, match
   and the HW6 tolerances (0.01 currency and counts, 0.0001 ratios and bps, exact text).
4. Extract check (Part D.3): sums the 2024 rows of data/growth_extract.csv to tier and
   to region and compares them with the Power BI values in the matching reconciliation rows
   -> reports/extract_check.csv.

Filter context is copied from the model, not the DAX code:
  * a slice is a date range from dim_date plus an optional row filter;
  * tier filters client_id through dim_client; region filters the FACT ROW's advisor_id
    through dim_advisor (that is how every fact table joins to dim_advisor in the model);
  * "last snapshot" = the latest snapshot_date with rows inside the slice (LASTNONBLANK);
  * LY = the slice's dates moved back one year (SAMEPERIODLASTYEAR), same row filter.

Run from anywhere:  python hw07/scripts/01_reconcile_kpis.py
Exits with code 1 if any required row is missing or does not match.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW = Path(__file__).resolve().parent.parent
DATA = HW.parent / "hw06" / "data"
REPORTS = HW / "reports"
EXTRACT = HW / "data" / "growth_extract.csv"
PBI_FILE = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else REPORTS / "powerbi_values.csv"
OUT_FILE = (PBI_FILE.parent if len(sys.argv) > 1 else REPORTS) / "kpi_reconciliation.csv"
EXTRACT_FILE = (PBI_FILE.parent if len(sys.argv) > 1 else REPORTS) / "extract_check.csv"

TOL_CURRENCY = 0.01
TOL_RATIO = 0.0001

MEASURES = {
    "Ending AUM": "currency", "Ending AUM LY": "currency", "AUM YoY %": "ratio",
    "Net Flows": "currency", "Market Change": "currency", "Organic Growth Rate": "ratio",
    "Market Change Rate": "ratio",
    "Ending Clients": "currency", "Avg AUM per Client": "currency", "Fee Yield (bps)": "ratio",
    "AUM-Weighted Alpha": "ratio", "Alpha Signal": "text", "Top 10 Client Share": "ratio",
}
SPLIT = ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Net Flows", "Market Change", "Organic Growth Rate",
         "Market Change Rate"]
PAGE2 = ["Ending AUM", "Ending Clients", "Avg AUM per Client", "Fee Yield (bps)", "AUM-Weighted Alpha",
         "Alpha Signal", "Top 10 Client Share"]
PAGE2_TIER = "UHNW"


# --------------------------------------------------------------------------- data
def load():
    def read(name, dates=()):
        return pd.read_csv(DATA / f"{name}.csv", parse_dates=list(dates), dtype={"zip_code": str})
    return {
        "date": read("dim_date", ["date"]),
        "client": read("dim_client", ["client_since"]),
        "advisor": read("dim_advisor"),
        "snap": read("fact_portfolio_snapshot", ["snapshot_date"]),
        "fees": read("fact_fees", ["fee_date"]),
        "tx": read("fact_transactions", ["txn_date"]),
    }


class Slice:
    """A filter context: a dim_date range plus optional client and advisor sets."""

    def __init__(self, label, start, end, clients=None, advisors=None):
        self.label, self.start, self.end = label, pd.Timestamp(start), pd.Timestamp(end)
        self.clients, self.advisors = clients, advisors

    def shifted(self, **offset):
        off = pd.DateOffset(**offset)
        return Slice(self.label, self.start - off, self.end - off, self.clients, self.advisors)


class Model:
    def __init__(self, t):
        self.t = t
        self.dmin, self.dmax = t["date"]["date"].min(), t["date"]["date"].max()

    def rows(self, table, date_col, s):
        df = self.t[table]
        lo, hi = max(s.start, self.dmin), min(s.end, self.dmax)
        df = df[(df[date_col] >= lo) & (df[date_col] <= hi)]
        if s.clients is not None:
            df = df[df["client_id"].isin(s.clients)]
        if s.advisors is not None:
            df = df[df["advisor_id"].isin(s.advisors)]
        return df

    def total_fees(self, s):
        return self.rows("fees", "fee_date", s)["amount"].sum()

    def net_flows(self, s):
        tx = self.rows("tx", "txn_date", s)
        if tx.empty:
            return np.nan
        return tx.loc[tx.txn_type == "Deposit", "amount"].sum() - tx.loc[tx.txn_type == "Withdrawal", "amount"].sum()

    def last_rows(self, s):
        snap = self.rows("snap", "snapshot_date", s)
        return snap if snap.empty else snap[snap.snapshot_date == snap.snapshot_date.max()]

    def ending_aum(self, s):
        last = self.last_rows(s)
        return np.nan if last.empty else last["aum"].sum()

    def ending_clients(self, s):
        last = self.last_rows(s)
        return np.nan if last.empty else float(last.client_id.nunique())

    def ending_aum_ly(self, s):
        return self.ending_aum(s.shifted(years=1))

    def yoy(self, s):
        ly = self.ending_aum_ly(s)
        return div(self.ending_aum(s) - ly, ly)

    def market_change(self, s):
        # IF ( NOT ISBLANK ( [Ending AUM LY] ), ( [Ending AUM] - [Ending AUM LY] ) - [Net Flows] )
        # Inside the IF, DAX treats a blank Ending AUM or Net Flows as 0.
        e, ly, nf = self.ending_aum(s), self.ending_aum_ly(s), self.net_flows(s)
        if np.isnan(ly):
            return np.nan
        return np.nan_to_num(e) - ly - np.nan_to_num(nf)

    def fee_yield(self, s):
        snap = self.rows("snap", "snapshot_date", s)
        return np.nan if snap.empty else div(self.total_fees(s) * 12 * 10_000, snap.aum.sum())

    def weighted_alpha(self, s):
        last = self.last_rows(s)
        last = last[last.is_return_suspect == 0]
        return np.nan if last.empty else div((last.aum * last.active_alpha_ytd).sum(), last.aum.sum())

    def alpha_signal(self, s):
        a = self.weighted_alpha(s)
        if np.isnan(a):
            return ""
        return "Outperforming" if a >= 0.02 else "Lagging" if a <= -0.02 else "In line"

    def top10_share(self, s):
        last = self.last_rows(s)
        if last.empty:
            return np.nan
        by_client = last.groupby("client_id").aum.sum()
        return div(by_client.nlargest(10).sum(), by_client.sum())

    def measure(self, name, s):
        return {
            "Ending AUM": self.ending_aum, "Ending AUM LY": self.ending_aum_ly, "AUM YoY %": self.yoy,
            "Net Flows": self.net_flows, "Market Change": self.market_change,
            "Organic Growth Rate": lambda x: div(self.net_flows(x), self.ending_aum_ly(x)),
            "Market Change Rate": lambda x: div(self.market_change(x), self.ending_aum_ly(x)),
            "Ending Clients": self.ending_clients,
            "Avg AUM per Client": lambda x: div(self.ending_aum(x), self.ending_clients(x)),
            "Fee Yield (bps)": self.fee_yield, "AUM-Weighted Alpha": self.weighted_alpha,
            "Alpha Signal": self.alpha_signal, "Top 10 Client Share": self.top10_share,
        }[name](s)


def div(a, b):
    """DIVIDE(): blank (NaN) when either side is blank or the denominator is zero."""
    if a is None or b is None or np.isnan(a) or np.isnan(b) or b == 0:
        return np.nan
    return a / b


def slices(t):
    y = ("2024-01-01", "2024-12-31")
    tiers = t["client"].groupby("client_tier").client_id.apply(set)
    regions = t["advisor"].groupby("region").advisor_id.apply(set)
    out = {"Year 2024": (Slice("Year 2024", *y), SPLIT)}
    for k, ids in tiers.items():
        out[f"2024 | {k}"] = (Slice(f"2024 | {k}", *y, clients=ids), SPLIT)
    for k, ids in regions.items():
        out[f"2024 | {k}"] = (Slice(f"2024 | {k}", *y, advisors=ids), SPLIT)
    out[f"Page 2 | 2024 | {PAGE2_TIER}"] = (Slice(f"Page 2 | 2024 | {PAGE2_TIER}", *y, clients=tiers[PAGE2_TIER]), PAGE2)
    return out, sorted(tiers.index), sorted(regions.index)


def compare(kind, pbi, pan):
    if kind == "text":
        p = "" if pd.isna(pbi) else str(pbi)
        q = "" if pd.isna(pan) else str(pan)
        return None, p == q
    if pd.isna(pbi) or pd.isna(pan):
        return None, pd.isna(pbi) and pd.isna(pan)
    diff = abs(float(pbi) - float(pan))
    return diff, diff <= (TOL_CURRENCY if kind == "currency" else TOL_RATIO)


# ------------------------------------------------------------- extract check
def extract_check(rec, tiers, regions):
    ex = pd.read_csv(EXTRACT)
    ex = ex[ex.year == 2024]
    cols = {"Ending AUM": "ending_aum", "Ending AUM LY": "ending_aum_ly", "Net Flows": "net_flows",
            "Market Change": "market_change"}
    lookup = {(r.measure, r.slice): r.powerbi_value for r in rec.itertuples()}   # the dashboard's number
    rows = []
    for dim, members in [("client_tier", tiers), ("region", regions)]:
        sums = ex.groupby(dim)[list(cols.values())].sum()
        for k in members:
            for meas, col in cols.items():
                ref = lookup.get((meas, f"2024 | {k}"))
                ext = float(sums.loc[k, col])
                diff = None if ref in (None, "") else abs(float(ref) - ext)
                rows.append({"dimension": dim, "member": k, "measure": meas, "extract_sum": round(ext, 2),
                             "powerbi_value": ref, "abs_diff": "" if diff is None else f"{diff:.4f}",
                             "match": diff is not None and diff <= TOL_CURRENCY})
    out = pd.DataFrame(rows)
    out.to_csv(EXTRACT_FILE, index=False)
    return out


def main():
    t = load()
    m = Model(t)
    sl, tiers, regions = slices(t)
    pandas_vals = {(meas, label): m.measure(meas, s) for label, (s, ms) in sl.items() for meas in ms}
    required = set(pandas_vals)

    if not PBI_FILE.exists():
        print(f"{PBI_FILE} not found: export the Power BI values first.")
        return 1
    pbi = pd.read_csv(PBI_FILE, dtype={"value": str}, keep_default_na=False)
    dupes = pbi[pbi.duplicated(["measure", "slice"], keep=False)]
    if len(dupes):
        raise SystemExit(f"powerbi_values.csv has {len(dupes)} duplicated (measure, slice) rows")

    rows = []
    for _, r in pbi.iterrows():
        key = (r.measure, r.slice)
        if key not in pandas_vals:
            raise SystemExit(f"Power BI row has no pandas twin: {key}")
        kind = MEASURES[r.measure]
        pbi_val = r.value if kind == "text" else (np.nan if r.value == "" else float(r.value))
        pan_val = pandas_vals[key]
        diff, ok = compare(kind, pbi_val, pan_val)
        rows.append({"measure": r.measure, "slice": r.slice, "powerbi_value": r.value,
                     "pandas_value": pan_val if kind == "text" else ("" if np.isnan(pan_val) else repr(float(pan_val))),
                     "abs_diff": "" if diff is None else f"{diff:.10f}", "match": ok})
    rec = pd.DataFrame(rows)
    REPORTS.mkdir(exist_ok=True)
    rec.to_csv(OUT_FILE, index=False)

    ex = extract_check(rec, tiers, regions)
    missing = required - set(zip(rec.measure, rec.slice))
    bad = rec[~rec.match]
    print(f"{len(rec)} rows reconciled -> {OUT_FILE}")
    print(f"  match: {int(rec.match.sum())}, mismatch: {len(bad)}, required rows missing: {len(missing)}")
    print(f"  extract check: {int(ex.match.sum())} of {len(ex)} tier/region sums match -> {EXTRACT_FILE}")
    for _, r in bad.iterrows():
        print(f"  MISMATCH {r.measure} [{r.slice}] powerbi={r.powerbi_value} pandas={r.pandas_value}")
    for k in sorted(missing):
        print(f"  MISSING  {k}")
    return 1 if len(bad) or missing or not ex.match.all() else 0


if __name__ == "__main__":
    sys.exit(main())
