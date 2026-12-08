"""Tests for wildcat.metrics against the Assignment 6 / Assignment 7 verified values.

Expected values come from hw06/reports/measure_reconciliation.csv and
hw07/reports/kpi_reconciliation.csv (Power BI = pandas, all rows matched).
Run from hw08/:  pytest -q
"""
import math

import pytest

from wildcat import data, metrics as m

CENT = 0.01          # currency tolerance (same as HW6)
RATIO = 1e-4         # ratio / bps tolerance (same as HW6)


@pytest.fixture(scope="module")
def tables():
    return data.load_tables()


@pytest.fixture(scope="module")
def monthly(tables):
    return data.build_monthly(tables)


@pytest.fixture(scope="module")
def y2024(monthly):
    return monthly[monthly["year"] == 2024]


def test_monthly_grain(monthly):
    """build_monthly is month x tier x advisor: 60 x 3 x 25 = 4,500 rows, one per key."""
    assert len(monthly) == 4_500
    assert not monthly.duplicated(["month", "client_tier", "advisor_id"]).any()


def test_firm_kpis_2024(y2024):
    """2024 firm-level KPIs match HW6 (Ending AUM, Total Fees, Net Flows, Effective Fee Rate)."""
    assert m.ending_aum(y2024) == pytest.approx(12_729_572_078.86, abs=CENT)
    assert m.total_fees(y2024) == pytest.approx(48_714_005.93, abs=CENT)
    assert m.net_flows(y2024) == pytest.approx(77_513_055.26, abs=CENT)
    assert m.effective_fee_rate_bps(y2024) == pytest.approx(45.532319907364, abs=RATIO)
    assert m.fee_yield_bps(y2024) == pytest.approx(43.154344109041, abs=RATIO)


def test_growth_split_2024(monthly):
    """2024 growth split matches HW7: LY, YoY, Market Change, Organic Growth; parts add up."""
    g = m.growth_split(monthly, 2024)
    assert g["ending_aum_ly"] == pytest.approx(10_644_971_737.00, abs=CENT)
    assert g["aum_yoy"] == pytest.approx(0.195829579764, abs=RATIO)
    assert g["market_change"] == pytest.approx(2_007_087_286.60, abs=CENT)
    assert g["organic_growth"] == pytest.approx(0.007281659095, abs=RATIO)
    # the bridge closes: LY + net flows + market change = ending AUM
    assert g["ending_aum_ly"] + g["net_flows"] + g["market_change"] == pytest.approx(g["ending_aum"], abs=CENT)


@pytest.mark.parametrize("tier, ending, flows, market", [
    ("Retail", 533_452_497.89, 44_184_047.61, 41_472_801.61),
    ("HNW", 2_548_521_154.33, 25_227_406.26, 393_139_597.65),
    ("UHNW", 9_647_598_426.64, 8_101_601.39, 1_572_474_887.34),
])
def test_tier_growth_split_2024(monthly, tier, ending, flows, market):
    """Each client tier's 2024 growth split matches the HW7 reconciliation rows."""
    g = m.growth_split(monthly[monthly["client_tier"] == tier], 2024)
    assert g["ending_aum"] == pytest.approx(ending, abs=CENT)
    assert g["net_flows"] == pytest.approx(flows, abs=CENT)
    assert g["market_change"] == pytest.approx(market, abs=CENT)


def test_region_northeast_2024(monthly):
    """One region (Northeast, via the fact row's advisor) matches HW7."""
    g = m.growth_split(monthly[monthly["region"] == "Northeast"], 2024)
    assert g["ending_aum"] == pytest.approx(4_530_738_631.38, abs=CENT)
    assert g["organic_growth"] == pytest.approx(0.008483931087, abs=RATIO)


def test_uhnw_segment_cards_2024(y2024):
    """HW7 Page 2 cards for UHNW 2024: clients, avg AUM, fee yield, alpha and signal."""
    u = y2024[y2024["client_tier"] == "UHNW"]
    assert m.ending_clients(u) == 244
    assert m.avg_aum_per_client(u) == pytest.approx(39_539_337.81, abs=CENT)
    assert m.fee_yield_bps(u) == pytest.approx(36.142212849272, abs=RATIO)
    assert m.weighted_alpha(u) == pytest.approx(0.014096625253, abs=RATIO)
    assert m.alpha_signal(m.weighted_alpha(u)) == "In line"


def test_trap_ending_aum_is_not_sum_of_months(y2024):
    """TRAP: Ending AUM is the December balance, not the sum of 12 monthly balances (~12x too big)."""
    summed = y2024["aum"].sum()
    assert m.ending_aum(y2024) != pytest.approx(summed, rel=0.01)
    assert summed > 10 * m.ending_aum(y2024)
    december = y2024[y2024["month"] == y2024["month"].max()]["aum"].sum()
    assert m.ending_aum(y2024) == pytest.approx(december, abs=CENT)


def test_trap_alpha_excludes_suspect_returns(tables, y2024):
    """TRAP: weighted alpha excludes is_return_suspect rows; including them gives a different number."""
    s = tables["fact_portfolio_snapshot"]
    dec = s[s["snapshot_date"] == "2024-12-01"]
    with_suspect = (dec["aum"] * dec["active_alpha_ytd"]).sum() / dec["aum"].sum()
    assert m.weighted_alpha(y2024) != pytest.approx(with_suspect, abs=1e-6)


def test_first_year_has_no_prior_year(monthly):
    """2020 is the first year: LY, YoY, Market Change and Organic Growth are NaN, not zero."""
    g = m.growth_split(monthly, 2020)
    for key in ("ending_aum_ly", "aum_yoy", "market_change", "organic_growth"):
        assert math.isnan(g[key]), key
    assert g["ending_aum"] == pytest.approx(8_130_190_789.37, abs=CENT)   # the balance itself exists


def test_money_formats_negative_and_missing():
    """money(): sign first for negatives, n/a for NaN, B/M/K units."""
    assert m.money(-1_234_567) == "-$1.2M"
    assert m.money(float("nan")) == "n/a"
    assert m.money(12_729_572_078.86, 2) == "$12.73B"
    assert m.money(77_513_055.26) == "$77.5M"
    assert m.money(-777_716_973.41, 2) == "-$777.72M"


def test_empty_slice_returns_nan(monthly):
    """An empty filter returns NaN (shown as n/a), never an error or a misleading zero."""
    empty = monthly[monthly["year"] == 1999]
    assert math.isnan(m.ending_aum(empty))
    assert math.isnan(m.effective_fee_rate_bps(empty))
    assert m.alpha_signal(m.weighted_alpha(empty)) == "n/a"
