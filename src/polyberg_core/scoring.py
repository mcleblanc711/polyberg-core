"""Scoring primitives shared by Prophet (scores sources), Polygraph (scores
your own book and your assistants) and any post-mortem battery.

Two principles carried over from Prophet and made non-negotiable here:

* **Shrink small samples.** A raw 82%-on-318-trades win rate and a raw
  46%-on-a-handful win rate are not comparable. ``summarize_beta_binomial``
  returns a posterior mean and a credible interval so they are.

* **Keep calibration and discrimination separate.** Reliability (calibration)
  and resolution (discrimination) are reported as distinct components of the
  Brier score, never collapsed into a single number.

``summarize_beta_binomial`` / ``BetaBinomialSummary`` are lifted verbatim from
``polyberg-prophet`` so Prophet can re-export them from here without any
behaviour change. The Brier helpers are new and live only here.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from math import exp, lgamma, log

__all__ = [
    "BetaBinomialSummary",
    "BrierDecomposition",
    "CalibrationBin",
    "brier_decomposition",
    "brier_score",
    "calibration_curve",
    "summarize_beta_binomial",
]


# --------------------------------------------------------------------------- #
# Beta-Binomial shrinkage (verbatim from polyberg_prophet.scoring.beta_binomial)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class BetaBinomialSummary:
    n: int
    successes: int
    failures: int
    posterior_mean: float
    ci_low: float
    ci_high: float


def summarize_beta_binomial(
    successes: int,
    n: int,
    *,
    alpha: float = 1.0,
    beta: float = 1.0,
    ci: float = 0.95,
) -> BetaBinomialSummary:
    """Posterior mean and credible interval for a hit-rate under a Beta prior.

    Defaults to a uniform ``Beta(1, 1)`` prior — the documented v1 choice
    (open decision #2 in the build brief). A market-implied prior is more
    principled but couples the prior to the thing being measured, so it is
    deliberately not the default.
    """
    if n < 0 or successes < 0 or successes > n:
        raise ValueError("successes must be between 0 and n")
    failures = n - successes
    post_alpha = alpha + successes
    post_beta = beta + failures
    tail = (1.0 - ci) / 2.0
    return BetaBinomialSummary(
        n=n,
        successes=successes,
        failures=failures,
        posterior_mean=post_alpha / (post_alpha + post_beta),
        ci_low=_beta_ppf(tail, post_alpha, post_beta),
        ci_high=_beta_ppf(1.0 - tail, post_alpha, post_beta),
    )


def _beta_ppf(q: float, alpha: float, beta: float) -> float:
    if q <= 0.0:
        return 0.0
    if q >= 1.0:
        return 1.0
    low = 0.0
    high = 1.0
    for _ in range(90):
        mid = (low + high) / 2.0
        if _beta_cdf(mid, alpha, beta) < q:
            low = mid
        else:
            high = mid
    return (low + high) / 2.0


def _beta_cdf(x: float, alpha: float, beta: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    log_beta = lgamma(alpha) + lgamma(beta) - lgamma(alpha + beta)
    front = exp(alpha * log(x) + beta * log(1.0 - x) - log_beta)
    if x < (alpha + 1.0) / (alpha + beta + 2.0):
        return front * _beta_continued_fraction(alpha, beta, x) / alpha
    return 1.0 - front * _beta_continued_fraction(beta, alpha, 1.0 - x) / beta


def _beta_continued_fraction(alpha: float, beta: float, x: float) -> float:
    max_iter = 200
    eps = 3.0e-14
    tiny = 1.0e-300
    qab = alpha + beta
    qap = alpha + 1.0
    qam = alpha - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (beta - m) * x / ((qam + m2) * (alpha + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(alpha + m) * (qab + m) * x / ((alpha + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


# --------------------------------------------------------------------------- #
# Brier score and its Murphy (1973) decomposition
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class BrierDecomposition:
    """Murphy's three-component decomposition: ``brier == reliability
    - resolution + uncertainty``.

    * ``reliability`` — calibration error (lower is better).
    * ``resolution`` — discrimination, how much forecasts separate outcomes
      from the base rate (higher is better).
    * ``uncertainty`` — irreducible variance of the outcomes themselves; a
      property of the sample, not the forecaster.
    """

    reliability: float
    resolution: float
    uncertainty: float
    brier: float


@dataclass(frozen=True)
class CalibrationBin:
    p_mean: float  # mean forecast in the bin
    observed_freq: float  # observed outcome frequency in the bin
    count: int


def _validate(forecasts: Sequence[float], outcomes: Sequence[int]) -> None:
    if len(forecasts) != len(outcomes):
        raise ValueError("forecasts and outcomes must have the same length")
    if not forecasts:
        raise ValueError("forecasts must be non-empty")
    for p in forecasts:
        if not 0.0 <= p <= 1.0:
            raise ValueError("forecasts must be probabilities in [0, 1]")
    for o in outcomes:
        if o not in (0, 1):
            raise ValueError("outcomes must be 0 or 1")


def brier_score(forecasts: Sequence[float], outcomes: Sequence[int]) -> float:
    """Mean squared error of probabilistic forecasts against {0, 1} outcomes."""
    _validate(forecasts, outcomes)
    return sum((p - o) ** 2 for p, o in zip(forecasts, outcomes, strict=True)) / len(forecasts)


def brier_decomposition(
    forecasts: Sequence[float],
    outcomes: Sequence[int],
    *,
    bins: int | None = None,
) -> BrierDecomposition:
    """Decompose the Brier score into reliability, resolution and uncertainty.

    By default (``bins=None``) forecasts are grouped by their exact value, one
    group per distinct forecast. With that grouping the identity
    ``brier == reliability - resolution + uncertainty`` holds exactly, because
    the within-group forecast variance is zero.

    Passing an integer ``bins`` uses ``bins`` equal-width bins over ``[0, 1]``
    instead; the identity then reconstructs the *binned* Brier (mean forecast
    per bin), which differs from the raw Brier by the discarded within-bin
    spread. Use exact grouping when you need the identity to close.
    """
    _validate(forecasts, outcomes)
    n = len(forecasts)
    base_rate = sum(outcomes) / n
    uncertainty = base_rate * (1.0 - base_rate)

    groups: dict[object, list[int]] = {}
    for i, p in enumerate(forecasts):
        key = p if bins is None else min(int(p * bins), bins - 1)
        groups.setdefault(key, []).append(i)

    reliability = 0.0
    resolution = 0.0
    for idx in groups.values():
        n_k = len(idx)
        mean_forecast = sum(forecasts[i] for i in idx) / n_k
        observed = sum(outcomes[i] for i in idx) / n_k
        reliability += n_k * (mean_forecast - observed) ** 2
        resolution += n_k * (observed - base_rate) ** 2
    reliability /= n
    resolution /= n

    return BrierDecomposition(
        reliability=reliability,
        resolution=resolution,
        uncertainty=uncertainty,
        brier=reliability - resolution + uncertainty,
    )


def calibration_curve(
    forecasts: Sequence[float],
    outcomes: Sequence[int],
    *,
    bins: int = 10,
) -> list[CalibrationBin]:
    """Reliability diagram data: per-bin mean forecast vs observed frequency.

    Kept separate from the Brier decomposition on purpose — calibration is a
    curve to inspect, not a scalar to optimise. Empty bins are omitted.
    """
    _validate(forecasts, outcomes)
    if bins < 1:
        raise ValueError("bins must be >= 1")
    buckets: dict[int, list[int]] = {}
    for i, p in enumerate(forecasts):
        key = min(int(p * bins), bins - 1)
        buckets.setdefault(key, []).append(i)

    curve: list[CalibrationBin] = []
    for key in sorted(buckets):
        idx = buckets[key]
        count = len(idx)
        curve.append(
            CalibrationBin(
                p_mean=sum(forecasts[i] for i in idx) / count,
                observed_freq=sum(outcomes[i] for i in idx) / count,
                count=count,
            )
        )
    return curve
