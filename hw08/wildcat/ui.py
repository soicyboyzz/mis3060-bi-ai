"""Streamlit helpers shared by the pages: filter caption, empty states, chart styling.

KPI logic stays in metrics.py; this file only presents.
"""
from dataclasses import dataclass

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ACCENT = "#0072B2"    # the one accent colour (same blue as the Assignment 7 report)
MUTED = "#B8C0CC"     # everything that is context, not the point
INK = "#1F2A37"


@dataclass
class Filters:
    year: int
    tiers: list
    regions: list
    all_tiers: list
    all_regions: list

    def describe(self) -> str:
        """One line naming the active filters, shown under every page title."""
        def part(sel, full, label):
            if not sel:
                return f"{label}: none selected"
            return f"{label}: all" if len(sel) == len(full) else f"{label}: {', '.join(sel)}"
        return " · ".join([f"Year: {self.year}", part(self.tiers, self.all_tiers, "Tier"),
                           part(self.regions, self.all_regions, "Region")])


def ctx() -> dict:
    """The data and filters prepared by streamlit_app.py for this run."""
    return st.session_state["ctx"]


def filter_caption(extra: str = "") -> None:
    """Caption stating the active shared filters (plus any page-specific ones)."""
    text = "Filters → " + ctx()["filters"].describe()
    st.caption(text + (f" · {extra}" if extra else ""))


def stop_if_empty(df: pd.DataFrame, what: str = "this filter combination") -> None:
    """Warn and stop the page when a filter leaves nothing to show (never a traceback or empty chart)."""
    has_rows = not df.empty and (df["clients"].sum() > 0 if "clients" in df else True)
    if not has_rows:
        st.warning(f"No data for {what}. Widen the filters in the sidebar (at least one tier and one region).",
                   icon=":material/filter_alt_off:")
        st.stop()


def style(fig: go.Figure, height: int = 360) -> go.Figure:
    """Shared Plotly layout: white background, quiet grid, readable font, no legend clutter."""
    fig.update_layout(template="plotly_white", height=height, margin=dict(l=10, r=10, t=10, b=10),
                      font=dict(size=13, color=INK), hoverlabel=dict(font_size=13),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0))
    return fig
