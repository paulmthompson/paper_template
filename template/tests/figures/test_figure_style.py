"""Tests for shared figure style and diagnostics overlay resolution."""

from __future__ import annotations

import matplotlib as mpl
from matplotlib.figure import Figure
from matplotlib.gridspec import GridSpec

from figures.styles.figure_style import (
    DiagnosticsOverlayOptions,
    FigureStyleOptions,
    apply_figure_style,
    apply_standard_axis_style,
    draw_placeholder_panel,
    resolve_diagnostics_options,
)


def test_apply_figure_style_sets_vector_fonttype() -> None:
    style = FigureStyleOptions(tick_labelsize=7.0, spine_linewidth=0.8)
    apply_figure_style(style)

    assert mpl.rcParams["pdf.fonttype"] == 42
    assert mpl.rcParams["ps.fonttype"] == 42
    assert style.resolved_axis_labelsize == 8.0
    assert style.resolved_tick_width == 0.8


def test_diagnostics_overlay_inheritance() -> None:
    top = DiagnosticsOverlayOptions(
        enabled=True,
        display_data_names=True,
        display_sample_sizes=True,
        display_summary_values=True,
    )
    resolved = resolve_diagnostics_options(
        top,
        {"display_sample_sizes": False},
        {"display_summary_values": None},
    )
    assert resolved.show_data_names is True
    assert resolved.show_sample_sizes is False
    assert resolved.show_summary_values is True

    silenced = resolve_diagnostics_options(top, {"enabled": False})
    assert silenced.show_data_names is False
    assert silenced.show_sample_sizes is False


def test_standard_axis_and_placeholder_render() -> None:
    style = FigureStyleOptions()
    fig = Figure(figsize=(3.0, 2.0))
    gs = GridSpec(1, 2, figure=fig)

    ax = fig.add_subplot(gs[0, 0])
    apply_standard_axis_style(ax, style)
    assert not ax.spines["top"].get_visible()
    assert not ax.spines["right"].get_visible()

    placeholder = draw_placeholder_panel(fig, gs[0, 1], "Schematic", style)
    assert len(placeholder.texts) == 1
