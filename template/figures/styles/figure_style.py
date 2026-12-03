"""Figure-wide Pydantic style configuration, diagnostics overlays, and Matplotlib helpers."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import matplotlib as mpl
from matplotlib import font_manager as fm
from matplotlib.axes import Axes
from matplotlib.colorbar import Colorbar
from matplotlib.figure import Figure
from matplotlib.gridspec import SubplotSpec
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter
from pydantic import BaseModel, Field

_NATURE_FONT_FAMILY = "Arial"
_NATURE_FONT_STRETCH = "condensed"
_NATURE_FONT_WEIGHT = "bold"
_NATURE_LEGEND_FONTSIZE = 5.0
_NATURE_TITLE_SIZE_OFFSET = 1.0
_ARIAL_CHECKED = False


def _ensure_arial_registered() -> None:
    """Register Windows Arial/Arial Narrow TTFs in WSL if Arial is absent."""
    global _ARIAL_CHECKED
    if _ARIAL_CHECKED:
        return
    _ARIAL_CHECKED = True

    if any(f.name == "Arial" for f in fm.fontManager.ttflist):
        return

    win_fonts = Path("/mnt/c/Windows/Fonts")
    if not win_fonts.is_dir():
        return

    for font_path in sorted(win_fonts.iterdir()):
        if font_path.name.lower().startswith("arial") and font_path.suffix.lower() == ".ttf":
            fm.fontManager.addfont(str(font_path))


class FigureStyleOptions(BaseModel):
    """Figure-wide typography and axis stroke geometry."""

    font_family: str = _NATURE_FONT_FAMILY
    font_stretch: str = _NATURE_FONT_STRETCH
    font_weight: str = _NATURE_FONT_WEIGHT
    tick_labelsize: float = Field(default=6.5, gt=0)
    axis_labelsize: float | None = Field(default=None, gt=0)
    title_fontsize: float | None = Field(default=None, gt=0)
    legend_fontsize: float = Field(default=_NATURE_LEGEND_FONTSIZE, gt=0)
    panel_label_fontsize: float = Field(default=9.0, gt=0)
    tick_length: float = Field(default=3.0, ge=0)
    spine_linewidth: float = Field(default=0.75, gt=0)
    tick_width: float | None = Field(default=None, gt=0)

    @property
    def resolved_axis_labelsize(self) -> float:
        """Return axis label font size, defaulting to ``tick_labelsize + offset``."""
        return (
            self.axis_labelsize
            if self.axis_labelsize is not None
            else self.tick_labelsize + _NATURE_TITLE_SIZE_OFFSET
        )

    @property
    def resolved_title_fontsize(self) -> float:
        """Return panel title font size, defaulting to ``tick_labelsize + offset``."""
        return (
            self.title_fontsize
            if self.title_fontsize is not None
            else self.tick_labelsize + _NATURE_TITLE_SIZE_OFFSET
        )

    @property
    def resolved_tick_width(self) -> float:
        """Return tick stroke width, defaulting to ``spine_linewidth``."""
        return self.tick_width if self.tick_width is not None else self.spine_linewidth


class DiagnosticsOverlayOptions(BaseModel):
    """Resolved diagnostic annotation intent flags for figure development."""

    enabled: bool = False
    display_data_names: bool = False
    display_sample_sizes: bool = False
    display_summary_values: bool = False

    @property
    def show_data_names(self) -> bool:
        """Return ``True`` when data-name overlays should be rendered."""
        return self.enabled and self.display_data_names

    @property
    def show_sample_sizes(self) -> bool:
        """Return ``True`` when sample-size overlays should be rendered."""
        return self.enabled and self.display_sample_sizes

    @property
    def show_summary_values(self) -> bool:
        """Return ``True`` when summary-statistic overlays should be rendered."""
        return self.enabled and self.display_summary_values


class DiagnosticsOverlayOverride(BaseModel):
    """Optional diagnostic flag overrides where ``None`` inherits from parent."""

    enabled: bool | None = None
    display_data_names: bool | None = None
    display_sample_sizes: bool | None = None
    display_summary_values: bool | None = None


def resolve_diagnostics_options(
    base: DiagnosticsOverlayOptions,
    *overrides: DiagnosticsOverlayOverride | dict[str, bool | None] | None,
) -> DiagnosticsOverlayOptions:
    """Resolve diagnostic overlay options via sequential non-``None`` inheritance.

    Parameters
    ----------
    base
        Top-level figure diagnostic defaults.
    *overrides
        Ordered overrides (for example ``plot_defaults``, named ``example``,
        and specific ``layout`` cell). Any field that is ``None`` or omitted
        inherits the preceding value.

    Returns
    -------
    DiagnosticsOverlayOptions
        Fully resolved diagnostic flags for a single panel.
    """
    state = base.model_dump()
    for raw_override in overrides:
        if raw_override is None:
            continue
        parsed = (
            raw_override
            if isinstance(raw_override, DiagnosticsOverlayOverride)
            else DiagnosticsOverlayOverride.model_validate(raw_override)
        )
        for field_name, value in parsed.model_dump().items():
            if value is not None:
                state[field_name] = value
    return DiagnosticsOverlayOptions.model_validate(state)


def apply_figure_style(style: FigureStyleOptions | None = None) -> None:
    """Apply publication-ready Matplotlib ``rcParams`` from ``FigureStyleOptions``."""
    resolved = style if style is not None else FigureStyleOptions()
    if resolved.font_family == "Arial":
        _ensure_arial_registered()
        has_arial = any(f.name == "Arial" for f in fm.fontManager.ttflist)
        font_family: str | list[str] = (
            "Arial" if has_arial else ["Liberation Sans Narrow", "Liberation Sans", "DejaVu Sans"]
        )
    else:
        font_family = resolved.font_family

    mpl.rcParams.update(
        {
            "font.family": font_family,
            "font.stretch": resolved.font_stretch,
            "font.weight": resolved.font_weight,
            "font.size": resolved.tick_labelsize,
            "axes.labelsize": resolved.resolved_axis_labelsize,
            "axes.labelweight": resolved.font_weight,
            "axes.titlesize": resolved.resolved_title_fontsize,
            "axes.titleweight": resolved.font_weight,
            "axes.linewidth": resolved.spine_linewidth,
            "xtick.labelsize": resolved.tick_labelsize,
            "ytick.labelsize": resolved.tick_labelsize,
            "xtick.major.size": resolved.tick_length,
            "ytick.major.size": resolved.tick_length,
            "xtick.major.width": resolved.resolved_tick_width,
            "ytick.major.width": resolved.resolved_tick_width,
            "legend.fontsize": resolved.legend_fontsize,
            "pdf.fonttype": 42,  # Editable TrueType text in Illustrator / Inkscape
            "ps.fonttype": 42,
        }
    )


def apply_standard_axis_style(
    ax: Axes,
    style: FigureStyleOptions,
    *,
    despine_top_right: bool = True,
) -> None:
    """Apply consistent tick and spine geometry to a single ``Axes``."""
    if despine_top_right:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    for spine in ax.spines.values():
        spine.set_linewidth(style.spine_linewidth)

    ax.tick_params(
        axis="both",
        which="major",
        labelsize=style.tick_labelsize,
        length=style.tick_length,
        width=style.resolved_tick_width,
    )


def _plain_log_tick_label(val: float, _pos: int | None = None) -> str:
    """Format positive logarithmic decade ticks as plain numbers (100, 10, 1, 0.1)."""
    if val <= 0.0:
        return ""
    if val >= 1.0 - 1e-9 and abs(val - round(val)) <= 1e-6 * val:
        return f"{round(val):d}"
    if val >= 1e-6:
        return f"{val:.8f}".rstrip("0").rstrip(".")
    return f"{val:g}"


def apply_plain_log_colorbar_ticks(cbar: Colorbar, style: FigureStyleOptions) -> None:
    """Style a ``LogNorm`` colorbar with plain decimal decade labels."""
    axis_obj = cbar.ax.xaxis if cbar.orientation == "horizontal" else cbar.ax.yaxis
    axis_obj.set_major_locator(LogLocator(base=10.0))
    axis_obj.set_major_formatter(FuncFormatter(_plain_log_tick_label))
    axis_obj.set_minor_locator(LogLocator(base=10.0, subs=(2, 3, 4, 5, 6, 7, 8, 9)))
    axis_obj.set_minor_formatter(NullFormatter())
    cbar.ax.tick_params(
        which="major",
        labelsize=style.tick_labelsize,
        length=style.tick_length,
        width=style.resolved_tick_width,
    )
    cbar.ax.tick_params(
        which="minor",
        length=max(1.2, 0.55 * style.tick_length),
        width=0.8 * style.resolved_tick_width,
    )
    cbar.outline.set_linewidth(style.spine_linewidth)


def apply_plain_log_axis_ticks(
    ax: Axes,
    style: FigureStyleOptions,
    *,
    axis: Literal["x", "y"] = "y",
) -> None:
    """Style a logarithmic x or y axis with plain decimal decade labels."""
    axis_obj = ax.xaxis if axis == "x" else ax.yaxis
    axis_obj.set_major_locator(LogLocator(base=10.0))
    axis_obj.set_major_formatter(FuncFormatter(_plain_log_tick_label))
    axis_obj.set_minor_locator(LogLocator(base=10.0, subs=(2, 3, 4, 5, 6, 7, 8, 9)))
    axis_obj.set_minor_formatter(NullFormatter())
    ax.tick_params(
        axis=axis,
        which="minor",
        length=max(1.2, 0.55 * style.tick_length),
        width=0.8 * style.resolved_tick_width,
    )


def draw_placeholder_panel(
    fig: Figure,
    parent_spec: SubplotSpec,
    text: str,
    style: FigureStyleOptions,
) -> Axes:
    """Draw a clean dashed placeholder box for a schematic or upcoming panel."""
    ax = fig.add_subplot(parent_spec)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_linewidth(style.spine_linewidth)
        spine.set_linestyle("--")
        spine.set_color("#888888")
    ax.set_facecolor("#F7F7F7")
    ax.text(
        0.5,
        0.5,
        text,
        transform=ax.transAxes,
        ha="center",
        va="center",
        fontsize=style.tick_labelsize,
        color="#555555",
    )
    return ax
