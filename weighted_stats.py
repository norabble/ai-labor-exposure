"""
weighted_stats.py — employment-weighted correlation and line fit for the validation stages.

Purpose:
  Every correlation in this project whose units are sectors, occupation groups or
  occupations weights each unit by its employment, so a 1.3M-worker sector does not
  count the same as an 18M-worker one. This module is the single implementation of
  that weighting and of the rule for which employment column weights a growth period.

Inputs:
  Array-likes of scores, growth values and employment weights supplied by the caller.
  No files are read.

Outputs:
  WeightedCorrelation and WeightedLinearFit records. No files are written.

The weight is start-of-period employment from the same table the growth comes from
(`start_employment_column`), so a unit is never weighted by its own outcome. The
p-value is the two-sided t-test on r·sqrt((n − 2)/(1 − r²)) with n − 2 degrees of
freedom, n being the number of units — identical to scipy.stats.pearsonr when the
weights are equal. The unweighted value travels with every result so output files can
report both.
"""

import re
from dataclasses import dataclass

import numpy as np
from scipy import stats

from analyze_bls import COMPOSITE_ANCHOR_YEAR

MINIMUM_UNITS = 3

GROWTH_COLUMN_PATTERN = re.compile(r"^(?:ss_)?(?:hist_)?(?:emp|wage)_growth_(?P<period>.+)$")
YEAR_PAIR_PATTERN = re.compile(r"^(?:pre_ai_)?(?P<start_year>\d{4})_\d{4}$")


@dataclass(frozen=True)
class WeightedCorrelation:
    """A weighted Pearson correlation with its unweighted counterpart."""

    r: float
    p: float
    n: int
    unweighted_r: float
    unweighted_p: float


@dataclass(frozen=True)
class WeightedLinearFit:
    """A weighted least-squares line with the unweighted slope for comparison."""

    slope: float
    intercept: float
    std_error: float
    residual_sd: float
    unweighted_slope: float


def start_employment_column(growth_column: str) -> str:
    """The employment column that weights a growth column: the period's start year.

    Composite growth is anchored at analyze_bls.COMPOSITE_ANCHOR_YEAR; pre-AI
    composites and year-over-year periods start at their first year. Wage growth is
    weighted by the same employment as the matching employment period.
    """
    column_match = GROWTH_COLUMN_PATTERN.fullmatch(growth_column)
    if column_match is None:
        raise ValueError(f"Not a recognised growth column, so no employment weight is defined: {growth_column!r}")
    period = column_match.group("period")
    if period == "composite":
        return f"TOT_EMP_{COMPOSITE_ANCHOR_YEAR}"
    period_match = YEAR_PAIR_PATTERN.fullmatch(period)
    if period_match is None:
        raise ValueError(f"Cannot read a start year from growth column {growth_column!r}")
    return f"TOT_EMP_{period_match.group('start_year')}"


def _usable_rows(x_values, y_values, weights) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Rows with finite x, y and a finite positive weight."""
    x_array = np.asarray(x_values, dtype=float)
    y_array = np.asarray(y_values, dtype=float)
    weight_array = np.asarray(weights, dtype=float)
    if not (len(x_array) == len(y_array) == len(weight_array)):
        raise ValueError("x, y and weights must have the same length")
    usable = np.isfinite(x_array) & np.isfinite(y_array) & np.isfinite(weight_array) & (weight_array > 0)
    if usable.sum() < MINIMUM_UNITS:
        raise ValueError(f"Need at least {MINIMUM_UNITS} units with a positive weight, got {int(usable.sum())}")
    return x_array[usable], y_array[usable], weight_array[usable]


def weighted_mean(values, weights) -> float:
    """Employment-weighted mean of `values`; rows with a missing value or a non-positive weight are dropped.

    Returns NaN when no row is usable. This is the aggregation every composite built
    from occupations uses, so a large occupation counts in proportion to its workers.
    """
    value_array = np.asarray(values, dtype=float)
    weight_array = np.asarray(weights, dtype=float)
    usable = np.isfinite(value_array) & np.isfinite(weight_array) & (weight_array > 0)
    if not usable.any():
        return float("nan")
    return float(np.average(value_array[usable], weights=weight_array[usable]))


def _two_sided_p(correlation: float, unit_count: int) -> float:
    """Two-sided p for a correlation over unit_count units, n − 2 degrees of freedom."""
    if abs(correlation) >= 1.0:
        return 0.0
    degrees_of_freedom = unit_count - 2
    t_statistic = correlation * np.sqrt(degrees_of_freedom / (1.0 - correlation**2))
    return float(2.0 * stats.t.sf(abs(t_statistic), degrees_of_freedom))


def _pearson(x_array: np.ndarray, y_array: np.ndarray, weight_array: np.ndarray) -> float:
    x_centered = x_array - np.average(x_array, weights=weight_array)
    y_centered = y_array - np.average(y_array, weights=weight_array)
    x_variance = np.average(x_centered**2, weights=weight_array)
    y_variance = np.average(y_centered**2, weights=weight_array)
    if x_variance <= 0 or y_variance <= 0:
        raise ValueError("Correlation is undefined: a variable has zero variance across the weighted units")
    correlation = np.average(x_centered * y_centered, weights=weight_array) / np.sqrt(x_variance * y_variance)
    return float(np.clip(correlation, -1.0, 1.0))


def weighted_pearson(x_values, y_values, weights) -> WeightedCorrelation:
    """Pearson correlation with each unit weighted by `weights` (employment).

    Units with a missing value or a missing, zero or negative weight are dropped.
    Raises ValueError when fewer than three units remain or a variable is constant.
    """
    x_array, y_array, weight_array = _usable_rows(x_values, y_values, weights)
    unit_count = len(x_array)
    correlation = _pearson(x_array, y_array, weight_array)
    unweighted_correlation = _pearson(x_array, y_array, np.ones(unit_count))
    return WeightedCorrelation(
        r=correlation,
        p=_two_sided_p(correlation, unit_count),
        n=unit_count,
        unweighted_r=unweighted_correlation,
        unweighted_p=_two_sided_p(unweighted_correlation, unit_count),
    )


def _line(x_array: np.ndarray, y_array: np.ndarray, weight_array: np.ndarray) -> tuple[float, float, float]:
    """Slope, intercept and weighted sum of squared x deviations."""
    x_mean = np.average(x_array, weights=weight_array)
    y_mean = np.average(y_array, weights=weight_array)
    x_sum_of_squares = float(np.sum(weight_array * (x_array - x_mean) ** 2))
    if x_sum_of_squares <= 0:
        raise ValueError("Slope is undefined: x has zero variance across the weighted units")
    slope = float(np.sum(weight_array * (x_array - x_mean) * (y_array - y_mean)) / x_sum_of_squares)
    return slope, float(y_mean - slope * x_mean), x_sum_of_squares


def weighted_linear_fit(x_values, y_values, weights) -> WeightedLinearFit:
    """Weighted least-squares line of y on x, each unit weighted by `weights`.

    The standard error treats the weights as relative precision and uses n − 2
    degrees of freedom, so equal weights reproduce scipy.stats.linregress.
    """
    x_array, y_array, weight_array = _usable_rows(x_values, y_values, weights)
    unit_count = len(x_array)
    slope, intercept, x_sum_of_squares = _line(x_array, y_array, weight_array)
    weighted_squared_residuals = float(np.sum(weight_array * (y_array - (intercept + slope * x_array)) ** 2))
    degrees_of_freedom = unit_count - 2
    if degrees_of_freedom > 0:
        std_error = float(np.sqrt(weighted_squared_residuals / degrees_of_freedom / x_sum_of_squares))
        residual_sd = float(np.sqrt(weighted_squared_residuals / weight_array.sum() * unit_count / degrees_of_freedom))
    else:
        std_error = residual_sd = float("nan")
    unweighted_slope, _, _ = _line(x_array, y_array, np.ones(unit_count))
    return WeightedLinearFit(
        slope=slope, intercept=intercept, std_error=std_error, residual_sd=residual_sd, unweighted_slope=unweighted_slope
    )
