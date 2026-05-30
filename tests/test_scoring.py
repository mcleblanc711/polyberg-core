from __future__ import annotations

import pytest

from polyberg_core.scoring import (
    brier_decomposition,
    brier_score,
    calibration_curve,
    summarize_beta_binomial,
)

# --------------------------------------------------------------------------- #
# Beta-Binomial shrinkage
# --------------------------------------------------------------------------- #


def test_beta_binomial_shrinks_small_sample_success_rate() -> None:
    # Same assertion Prophet relies on; guards the verbatim lift.
    summary = summarize_beta_binomial(successes=1, n=1, alpha=1.0, beta=1.0)
    assert summary.posterior_mean == 2 / 3
    assert summary.posterior_mean != 1.0
    assert summary.ci_low < summary.posterior_mean < summary.ci_high
    assert summary.ci_high - summary.ci_low > 0.5


def test_large_sample_has_tighter_interval_than_small() -> None:
    # Hormuz 82% on 318 trades vs a thin 46% sample: shrinkage makes the
    # raw rates comparable, and the big sample's interval is far tighter.
    hormuz = summarize_beta_binomial(successes=261, n=318)
    thin = summarize_beta_binomial(successes=6, n=13)
    assert hormuz.posterior_mean > 0.8
    assert (hormuz.ci_high - hormuz.ci_low) < (thin.ci_high - thin.ci_low)


def test_beta_binomial_rejects_impossible_counts() -> None:
    with pytest.raises(ValueError):
        summarize_beta_binomial(successes=5, n=3)


# --------------------------------------------------------------------------- #
# Brier score
# --------------------------------------------------------------------------- #


def test_brier_score_perfect_and_worst() -> None:
    assert brier_score([1.0, 0.0, 1.0], [1, 0, 1]) == 0.0
    assert brier_score([0.0, 1.0], [1, 0]) == 1.0


def test_brier_score_matches_manual() -> None:
    assert brier_score([0.7, 0.2], [1, 0]) == pytest.approx((0.09 + 0.04) / 2)


def test_brier_score_validates_inputs() -> None:
    with pytest.raises(ValueError):
        brier_score([0.5], [1, 0])  # length mismatch
    with pytest.raises(ValueError):
        brier_score([1.5], [1])  # out of range
    with pytest.raises(ValueError):
        brier_score([0.5], [2])  # non-binary outcome


# --------------------------------------------------------------------------- #
# Murphy decomposition
# --------------------------------------------------------------------------- #


def test_decomposition_identity_is_exact_for_discrete_forecasts() -> None:
    forecasts = [0.2, 0.2, 0.8, 0.8, 0.5, 0.5, 0.2, 0.8]
    outcomes = [0, 1, 1, 1, 0, 1, 0, 0]
    d = brier_decomposition(forecasts, outcomes)
    assert d.brier == pytest.approx(d.reliability - d.resolution + d.uncertainty)
    assert d.brier == pytest.approx(brier_score(forecasts, outcomes))


def test_perfectly_calibrated_forecaster_has_near_zero_reliability() -> None:
    # In each forecast group the observed frequency equals the forecast.
    forecasts = [0.25, 0.25, 0.25, 0.25, 0.75, 0.75, 0.75, 0.75]
    outcomes = [1, 0, 0, 0, 1, 1, 1, 0]  # 25% then 75% within-group
    d = brier_decomposition(forecasts, outcomes)
    assert d.reliability == pytest.approx(0.0, abs=1e-12)


def test_binned_decomposition_reconstructs_binned_brier() -> None:
    forecasts = [0.05, 0.15, 0.55, 0.95, 0.42, 0.61]
    outcomes = [0, 0, 1, 1, 0, 1]
    d = brier_decomposition(forecasts, outcomes, bins=10)
    # Identity always closes against the decomposition's own .brier field.
    assert d.brier == pytest.approx(d.reliability - d.resolution + d.uncertainty)


def test_components_are_non_negative() -> None:
    forecasts = [0.1, 0.4, 0.6, 0.9, 0.3, 0.7]
    outcomes = [0, 1, 0, 1, 0, 1]
    d = brier_decomposition(forecasts, outcomes)
    assert d.reliability >= 0.0
    assert d.resolution >= 0.0
    assert 0.0 <= d.uncertainty <= 0.25


# --------------------------------------------------------------------------- #
# Calibration curve
# --------------------------------------------------------------------------- #


def test_calibration_curve_bins_and_counts() -> None:
    forecasts = [0.05, 0.15, 0.16, 0.95]
    outcomes = [0, 1, 0, 1]
    curve = calibration_curve(forecasts, outcomes, bins=10)
    assert sum(b.count for b in curve) == 4
    # The two 0.1x forecasts share a bin with observed frequency 0.5.
    mid = next(b for b in curve if 0.1 <= b.p_mean < 0.2)
    assert mid.count == 2
    assert mid.observed_freq == pytest.approx(0.5)


def test_calibration_curve_omits_empty_bins() -> None:
    curve = calibration_curve([0.0, 1.0], [0, 1], bins=10)
    assert len(curve) == 2


def test_calibration_curve_rejects_bad_bins() -> None:
    with pytest.raises(ValueError):
        calibration_curve([0.5], [1], bins=0)
