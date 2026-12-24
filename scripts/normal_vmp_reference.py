"""Independent Normal mean-field trajectory, not the joint posterior quadrature.

Command-line inputs are the observation and iteration counts, sample mean and
centered sum of squares, Normal prior mean and variance, Gamma prior shape and
rate, and the initial mean factor's mean and variance. Each output row gives the
mean, variance, and expected precision after a complete sweep.
"""

import sys


def coordinate_trajectory(n, iterations, center, scatter, m0, v0, a0, b0, mu, variance):
    """Iterate the expected log joint from sufficient statistics only."""
    prior_precision = 1 / v0
    prior_weighted_mean = m0 * prior_precision
    observation_sum = n * center
    shape = a0 + n / 2
    base_rate = b0 + scatter / 2

    for _ in range(iterations):
        # The likelihood sends the precision message using the incoming q(m).
        # Only that initial marginal is used before the first stored sweep.
        rate = base_rate + n / 2 * ((mu - center) ** 2 + variance)
        precision = shape / rate
        variance = 1 / (prior_precision + n * precision)
        mu = variance * (prior_weighted_mean + observation_sum * precision)
        yield mu, variance, precision


if __name__ == "__main__":
    n, iterations, *moments = sys.argv[1:]
    for row in coordinate_trajectory(int(n), int(iterations), *map(float, moments)):
        print(*row, sep=",")
