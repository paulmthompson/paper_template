rule example_figure:
    input:
        options="workflow/figures/example_figure/figure_options.yaml",
        code=[
            "figures/styles/figure_style.py",
            "figures/example_signal/options.py",
            "figures/example_signal/draw.py",
            "workflow/figures/components/example_signal/load_data.py",
            "workflow/figures/example_figure/stitch.py",
        ],
    output:
        "results/figures/example_figure/example_figure.pdf",
    shell:
        "uv run python -m workflow.figures.example_figure.stitch --options {input.options} --output {output}"
