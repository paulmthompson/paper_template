# `figures/` — Layer 1 Pure Plotting Library

Modules under `figures/` answer a single question: **"Given in-memory data and Pydantic options, how do I draw this panel?"**

## Hard Architectural Boundaries

1. **Zero repository coupling:** Never import from `workflow/`, never hardcode `data/` or `results/` paths, and never read Snakemake/DVC configs directly.
2. **Composable geometry (`SubplotSpec`):** Every drawing entry point accepts `(fig: Figure, parent_spec: SubplotSpec, data, options, style)` and subdivides `parent_spec` via `GridSpecFromSubplotSpec` when needed. The exact same function renders both standalone Layer 2 component PDFs and stitched Layer 3 multi-panel figures.
3. **Shared typography & stroke geometry:** Use `FigureStyleOptions`, `apply_figure_style`, and `apply_standard_axis_style` from `figures/styles/figure_style.py`.
4. **Vector PDF hygiene:** Keep `pdf.fonttype = 42` (editable TrueType text in Illustrator/Inkscape), crisp vector spines/ticks/lines, and `rasterized=True` on dense `pcolormesh` or image artists.
5. **Diagnostics overlays:** Accept `DiagnosticsOverlayOptions` (`enabled`, `display_data_names`, `display_sample_sizes`, `display_summary_values`) so development overlays live directly inside normal components rather than separate plotting paths.

## Adding a New Panel Component

```text
figures/<component_name>/
├── __init__.py
├── options.py   # Pydantic BaseModel for component display options
└── draw.py      # Typed dataclass input + draw_<component_name>(fig, parent_spec, ...)
```

Always pair a new component with a unit test under `tests/figures/test_<component_name>.py` rendering onto a headless Matplotlib `Figure`.
