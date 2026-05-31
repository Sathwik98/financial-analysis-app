"""Shared helpers to keep Plotly figures consistent with the dark UI."""

from __future__ import annotations

import plotly.graph_objects as go

DARK_LAYOUT = dict(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#f5f5f5"),
)


def style_dark(fig: go.Figure, **layout_overrides) -> go.Figure:
    """Apply the shared dark layout (transparent bg) to a Plotly figure."""
    fig.update_layout(**DARK_LAYOUT, **layout_overrides)
    return fig
