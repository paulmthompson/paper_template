"""Standalone Layer 2 CLI driver rendering ``example_signal`` to PDF."""

from __future__ import annotations

import argparse
from pathlib import Path

from matplotlib.backends.backend_pdf import FigureCanvasPdf
from matplotlib.figure import Figure
from matplotlib.gridspec import GridSpec

from figures.example_signal.draw import draw_example_signal
from figures.example_signal.options import ExampleSignalOptions
from figures.styles.figure_style import (
    DiagnosticsOverlayOptions,
    FigureStyleOptions,
    apply_figure_style,
)
from workflow.figures.components.example_signal.load_data import load_example_signal_data


def build_parser() -> argparse.ArgumentParser:
    """Build CLI argument parser for the standalone ``example_signal`` driver."""
    parser = argparse.ArgumentParser(description="Render standalone example_signal component PDF.")
    parser.add_argument("--output", type=Path, required=True, help="Destination PDF path.")
    parser.add_argument(
        "--diagnostics",
        action="store_true",
        help="Enable diagnostic overlay annotations on the standalone panel.",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    """Render standalone ``example_signal`` component PDF."""
    args = build_parser().parse_args(argv)
    style = FigureStyleOptions()
    apply_figure_style(style)

    data = load_example_signal_data()
    options = ExampleSignalOptions(
        title="Example Signal (Standalone)",
        diagnostics=DiagnosticsOverlayOptions(
            enabled=bool(args.diagnostics),
            display_data_names=True,
            display_sample_sizes=True,
            display_summary_values=True,
        ),
    )

    fig = Figure(figsize=(3.4, 2.2))
    FigureCanvasPdf(fig)
    gs = GridSpec(1, 1, figure=fig, left=0.18, right=0.96, bottom=0.22, top=0.86)
    draw_example_signal(fig, gs[0, 0], data, options, style)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, format="pdf")


if __name__ == "__main__":
    main()
