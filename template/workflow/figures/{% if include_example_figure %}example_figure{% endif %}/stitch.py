"""Layer 3 multi-panel stitcher for ``example_figure``."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import yaml
from matplotlib.backends.backend_pdf import FigureCanvasPdf
from matplotlib.figure import Figure
from matplotlib.gridspec import GridSpec
from pydantic import BaseModel, Field

from figures.example_signal.draw import draw_example_signal
from figures.example_signal.options import ExampleSignalOptions
from figures.styles.figure_style import (
    DiagnosticsOverlayOptions,
    FigureStyleOptions,
    apply_figure_style,
    resolve_diagnostics_options,
)
from workflow.figures.components.example_signal.load_data import load_example_signal_data


class ExampleSpec(BaseModel):
    """Named reusable data selector for ``example_signal`` panels."""

    dataset_name: str
    frequency_hz: float = Field(gt=0)
    decay_rate: float = Field(ge=0)
    sample_count: int = Field(ge=0)
    overrides: dict[str, Any] = Field(default_factory=dict)


class PanelSpec(BaseModel):
    """Single cell entry in the ``example_figure`` outer layout."""

    label: str
    component: str
    example: str
    overrides: dict[str, Any] = Field(default_factory=dict)


class LayoutSpec(BaseModel):
    """Outer ``GridSpec`` geometry for ``example_figure``."""

    figsize_in: tuple[float, float] = (6.8, 2.4)
    left: float = 0.09
    right: float = 0.98
    bottom: float = 0.20
    top: float = 0.84
    wspace: float = 0.34
    width_ratios: list[float] = Field(default_factory=lambda: [1.0, 1.0])
    panels: list[PanelSpec]


class ExampleFigureOptions(BaseModel):
    """Validated YAML schema for ``example_figure/figure_options.yaml``."""

    style: FigureStyleOptions = Field(default_factory=FigureStyleOptions)
    diagnostics: DiagnosticsOverlayOptions = Field(default_factory=DiagnosticsOverlayOptions)
    examples: dict[str, ExampleSpec]
    plot_defaults: dict[str, dict[str, Any]] = Field(default_factory=dict)
    layout: LayoutSpec


def load_figure_options(yaml_path: str | Path) -> ExampleFigureOptions:
    """Load and validate ``figure_options.yaml`` into :class:`ExampleFigureOptions`."""
    raw = yaml.safe_load(Path(yaml_path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        msg = f"Expected mapping in figure options YAML: {yaml_path}"
        raise ValueError(msg)
    return ExampleFigureOptions.model_validate(raw)


def resolve_example_signal_options(
    config: ExampleFigureOptions,
    panel: PanelSpec,
) -> ExampleSignalOptions:
    """Resolve ``ExampleSignalOptions`` using 4-level override precedence.

    Precedence order:
    1. Layer 1 defaults (:class:`ExampleSignalOptions`)
    2. ``config.plot_defaults[panel.component]``
    3. ``config.examples[panel.example].overrides``
    4. ``panel.overrides``
    """
    example = config.examples[panel.example]
    plot_default_raw = dict(config.plot_defaults.get(panel.component, {}))
    example_raw = dict(example.overrides)
    cell_raw = dict(panel.overrides)

    diag = resolve_diagnostics_options(
        config.diagnostics,
        plot_default_raw.pop("diagnostics", None),
        example_raw.pop("diagnostics", None),
        cell_raw.pop("diagnostics", None),
    )
    merged: dict[str, Any] = {}
    merged.update(plot_default_raw)
    merged.update(example_raw)
    merged.update(cell_raw)
    merged["diagnostics"] = diag
    return ExampleSignalOptions.model_validate(merged)


def stitch_example_figure(config: ExampleFigureOptions, output_path: Path) -> Path:
    """Compose ``example_figure`` panels via ``GridSpec`` and write vector PDF."""
    apply_figure_style(config.style)

    layout = config.layout
    fig = Figure(figsize=layout.figsize_in)
    FigureCanvasPdf(fig)
    gs = GridSpec(
        1,
        len(layout.panels),
        figure=fig,
        left=layout.left,
        right=layout.right,
        bottom=layout.bottom,
        top=layout.top,
        wspace=layout.wspace,
        width_ratios=layout.width_ratios,
    )

    for idx, panel in enumerate(layout.panels):
        if panel.component != "example_signal":
            msg = f"Unsupported example_figure component: {panel.component!r}"
            raise ValueError(msg)
        example = config.examples[panel.example]
        data = load_example_signal_data(
            dataset_name=example.dataset_name,
            frequency_hz=example.frequency_hz,
            decay_rate=example.decay_rate,
            sample_count=example.sample_count,
        )
        options = resolve_example_signal_options(config, panel)
        ax = draw_example_signal(fig, gs[0, idx], data, options, config.style)
        ax.text(
            -0.16,
            1.08,
            panel.label,
            transform=ax.transAxes,
            fontsize=config.style.panel_label_fontsize,
            fontweight="bold",
            ha="left",
            va="bottom",
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, format="pdf")
    return output_path


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser for ``example_figure`` stitching."""
    parser = argparse.ArgumentParser(
        description="Stitch example_figure PDF from figure_options.yaml."
    )
    parser.add_argument(
        "--options",
        type=Path,
        default=Path("workflow/figures/example_figure/figure_options.yaml"),
        help="Path to figure_options.yaml.",
    )
    parser.add_argument("--output", type=Path, required=True, help="Destination PDF path.")
    return parser


def main(argv: list[str] | None = None) -> None:
    """CLI entry point for stitching ``example_figure``."""
    args = build_parser().parse_args(argv)
    config = load_figure_options(args.options)
    stitch_example_figure(config, args.output)


if __name__ == "__main__":
    main()
