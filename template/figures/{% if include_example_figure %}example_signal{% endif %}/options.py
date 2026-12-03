"""Pydantic display options for the example signal trace panel."""

from __future__ import annotations

from pydantic import BaseModel, Field

from figures.styles.figure_style import DiagnosticsOverlayOptions


class ExampleSignalOptions(BaseModel):
    """Display options for :func:`figures.example_signal.draw.draw_example_signal`."""

    line_color: str = "#1F5A96"
    linewidth: float = Field(default=1.2, gt=0)
    xlabel: str = "Time (s)"
    ylabel: str = "Signal (a.u.)"
    title: str | None = None
    diagnostics: DiagnosticsOverlayOptions = Field(default_factory=DiagnosticsOverlayOptions)
