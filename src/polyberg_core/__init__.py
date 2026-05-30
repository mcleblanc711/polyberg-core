"""polyberg-core — the shared data contract for the Polyberg system.

Two surfaces:

* ``polyberg_core.taxonomy`` — the enums all three apps agree on.
* ``polyberg_core.scoring`` — the shrinkage and Brier primitives all three
  apps score with.
"""

from __future__ import annotations

from polyberg_core.scoring import (
    BetaBinomialSummary,
    BrierDecomposition,
    CalibrationBin,
    brier_decomposition,
    brier_score,
    calibration_curve,
    summarize_beta_binomial,
)
from polyberg_core.taxonomy import (
    Assistant,
    Attribution,
    ExitReason,
    OracleType,
    Project,
    ThesisBucket,
)

__all__ = [
    "Assistant",
    "Attribution",
    "BetaBinomialSummary",
    "BrierDecomposition",
    "CalibrationBin",
    "ExitReason",
    "OracleType",
    "Project",
    "ThesisBucket",
    "brier_decomposition",
    "brier_score",
    "calibration_curve",
    "summarize_beta_binomial",
]
