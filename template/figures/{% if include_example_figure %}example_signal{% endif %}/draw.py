"""Pure Matplotlib renderer for the example signal trace component."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.gridspec import SubplotSpec
from numpy.typing import NDArray

from figures.example_signal.options import ExampleSignalOptions
from figures.styles.figure_style import FigureStyleOptions, apply_standard_axis_style


@dataclass(frozen=True)
class ExampleSignalData:
    """In-memory data contract for :func:`draw_example_signal`.

    Parameters
    ----------
    time_s
        1D time axis in seconds.
    amplitude
        1D signal amplitude values matching ``time_s``.
    dataset_name
        Human-readable identifier shown when ``diagnostics.display_data_names`` is enabled.
    sample_count
        Number of trials or observations aggregated into this trace.
    """

    time_s: NDArray[np.float64]
    amplitude: NDArray[np.float64]
    dataset_name: str
    sample_count: int


def _format_diagnostics_lines(
    data: ExampleSignalData,
    options: ExampleSignalOptions,
) -> list[str]:
    """Build diagnostic annotation lines according to resolved intent flags."""
    diag = options.diagnostics
    lines: list[str] = []
    if diag.show_data_names:
        lines.append(f"data: {data.dataset_name}")
    if diag.show_sample_sizes:
        lines.append(f"n = {data.sample_count}")
    if diag.show_summary_values and data.amplitude.size > 0:
        peak = float(np.max(np.abs(data.amplitude)))
        rms = float(np.sqrt(np.mean(data.amplitude**2)))
        lines.append(f"peak={peak:.2f}, rms={rms:.2f}")
    return lines


def draw_example_signal(
    fig: Figure,
    parent_spec: SubplotSpec,
    data: ExampleSignalData,
    options: ExampleSignalOptions,
    style: FigureStyleOptions,
) -> Axes:
    """Draw a 1D signal trace with optional development diagnostics overlays.

    Parameters
    ----------
    fig
        Target Matplotlib figure.
    parent_spec
        ``SubplotSpec`` slot provided by either a standalone driver or a stitcher.
    data
        Typed signal data contract.
    options
        Component display and diagnostic overlay options.
    style
        Figure-wide typography and stroke geometry.

    Returns
    -------
    matplotlib.axes.Axes
        Rendered axes instance.
    """
    ax = fig.add_subplot(parent_spec)
    ax.plot(
        data.time_s,
        data.amplitude,
        color=options.line_color,
        linewidth=options.linewidth,
    )
    ax.set_xlabel(options.xlabel, fontsize=style.resolved_axis_labelsize)
    ax.set_ylabel(options.ylabel, fontsize=style.resolved_axis_labelsize)
    if options.title:
        ax.set_title(options.title, fontsize=style.resolved_title_fontsize)

    apply_standard_axis_style(ax, style)

    diag_lines = _format_diagnostics_lines(data, options)
    if diag_lines:
        ax.text(
            0.98,
            0.96,
            "\n".join(diag_lines),
            transform=ax.transAxes,
            ha="right",
            va="top",
            fontsize=max(4.5, style.tick_labelsize - 1.0),
            color="#333333",
            bbox={
                "boxstyle": "round,pad=0.25",
                "facecolor": "#FFF9DB",
                "edgecolor": "#C9A227",
                "linewidth": 0.5,
                "alpha": 0.9,
            },
        )
    return ax
