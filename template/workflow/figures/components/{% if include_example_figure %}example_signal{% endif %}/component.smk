rule component_example_signal:
    input:
        "figures/styles/figure_style.py",
        "figures/example_signal/options.py",
        "figures/example_signal/draw.py",
        "workflow/figures/components/example_signal/load_data.py",
        "workflow/figures/components/example_signal/driver.py",
    output:
        "results/figures/components/example_signal.pdf",
    shell:
        "uv run python -m workflow.figures.components.example_signal.driver --output {output}"
