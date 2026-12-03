"""Shared figure typography, diagnostics overlay options, and Matplotlib helpers."""

from figures.styles.figure_style import (
    DiagnosticsOverlayOptions,
    DiagnosticsOverlayOverride,
    FigureStyleOptions,
    apply_figure_style,
    apply_plain_log_axis_ticks,
    apply_plain_log_colorbar_ticks,
    apply_standard_axis_style,
    draw_placeholder_panel,
    resolve_diagnostics_options,
)

__all__ = [
    "DiagnosticsOverlayOptions",
    "DiagnosticsOverlayOverride",
    "FigureStyleOptions",
    "apply_figure_style",
    "apply_plain_log_axis_ticks",
    "apply_plain_log_colorbar_ticks",
    "apply_standard_axis_style",
    "draw_placeholder_panel",
    "resolve_diagnostics_options",
]
