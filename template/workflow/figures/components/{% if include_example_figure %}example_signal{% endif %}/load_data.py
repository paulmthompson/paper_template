"""Layer 2 data adapter for the ``example_signal`` component.

Replace this synthetic loader with reads from ``data/processed/`` or ``results/``
as you add real project panels.
"""

from __future__ import annotations

import numpy as np

from figures.example_signal.draw import ExampleSignalData


def load_example_signal_data(
    *,
    dataset_name: str = "demo_session_a",
    frequency_hz: float = 2.0,
    decay_rate: float = 1.2,
    sample_count: int = 24,
) -> ExampleSignalData:
    """Build a deterministic damped-oscillation trace for template verification.

    Parameters
    ----------
    dataset_name
        Label attached to the returned :class:`ExampleSignalData`.
    frequency_hz
        Oscillation frequency in Hz.
    decay_rate
        Exponential envelope decay constant (1/s).
    sample_count
        Synthetic trial count surfaced when diagnostic overlays are enabled.

    Returns
    -------
    ExampleSignalData
        Typed Layer 1 data object ready for :func:`draw_example_signal`.
    """
    time_s = np.linspace(0.0, 2.0, 400, dtype=np.float64)
    amplitude = (np.exp(-decay_rate * time_s) * np.sin(2.0 * np.pi * frequency_hz * time_s)).astype(
        np.float64
    )
    return ExampleSignalData(
        time_s=time_s,
        amplitude=amplitude,
        dataset_name=dataset_name,
        sample_count=sample_count,
    )
