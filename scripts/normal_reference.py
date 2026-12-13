"""Numerical reference after analytically integrating the independent Gamma precision."""

from __future__ import annotations

import math
import statistics
from typing import NamedTuple


RADIUS = 10
INTERVALS = 8192
REFINED_RADIUS = 12
CHECK_DIGITS = 10


class Reference(NamedTuple):
    mean: float
    variance: float
    precision: float


def rate_parts(data, mu, variance, prior_rate):
    """Return the plug-in rate and the additional rate from uncertainty."""
    if not data or variance < 0 or prior_rate <= 0:
        raise ValueError("Need data, nonnegative variance and positive rate")
    center = statistics.fmean(data)
    scatter = math.fsum((y - center) ** 2 for y in data)
    return (prior_rate + (scatter + len(data) * (mu - center) ** 2) / 2,
            len(data) * variance / 2)


def integrate(p, data, *, radius=RADIUS, intervals=INTERVALS):
    """Composite Simpson rule over a finite interval in prior standard deviations.

    This is a reference calculation for the declared exercise. Check resolution
    and the integration window if adapting it to a different sample or prior.
    """
    if not data or intervals < 2 or intervals % 2 or radius <= 0:
        raise ValueError("Use data, an even positive interval count and a positive radius")
    n = len(data)
    m0, scale = p["m_prior_mean"], math.sqrt(p["m_prior_variance"])
    shape = p["w_prior_shape"] + n / 2
    center = statistics.fmean(data)
    rate_min = rate_parts(data, center, 0, p["w_prior_rate"])[0]
    offsets = range(intervals + 1)
    grid = [m0 + radius * scale * (2 * j / intervals - 1) for j in offsets]
    rates = [rate_min + n * (x - center) ** 2 / 2 for x in grid]

    # Divide the likelihood by its maximum. The common Simpson factor h/3
    # also cancels from all ratios. Use central moments for the variance.
    weights = []
    for j, (x, rate) in enumerate(zip(grid, rates)):
        coefficient = 1 if j in (0, intervals) else 4 if j % 2 else 2
        kernel = math.exp(-0.5 * ((x - m0) / scale) ** 2) * (rate_min / rate) ** shape
        weights.append(coefficient * kernel)
    total = math.fsum(weights)

    def expect(values):
        return math.fsum(v * w for v, w in zip(values, weights)) / total

    mean = expect(grid)
    return Reference(mean, expect((x - mean) ** 2 for x in grid),
                     expect(shape / rate for rate in rates))


def checked_reference(p, data):
    reference = integrate(p, data)
    refined = integrate(p, data, radius=REFINED_RADIUS, intervals=2 * INTERVALS)
    drift = max(abs(x - y) for x, y in zip(reference, refined))
    if drift >= 10.0 ** -CHECK_DIGITS:
        raise ValueError("Reference changed under quadrature refinement")
    return reference, drift
