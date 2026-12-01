"""Tests for weighted_stats: the employment-weighted correlation, line fit, and weight-column rule."""

import numpy as np
import pytest
from scipy import stats

from weighted_stats import start_employment_column, weighted_linear_fit, weighted_mean, weighted_pearson


@pytest.fixture
def sector_sample():
    random_generator = np.random.default_rng(20261116)
    score_values = random_generator.normal(size=22)
    growth_values = 0.4 * score_values + random_generator.normal(size=22)
    return score_values, growth_values


class TestWeightedPearson:
    def test_weighted_pearson_equal_weights_matches_scipy(self, sector_sample):
        score_values, growth_values = sector_sample
        expected_r, expected_p = stats.pearsonr(score_values, growth_values)
        correlation = weighted_pearson(score_values, growth_values, np.full(22, 7.0))
        assert correlation.r == pytest.approx(expected_r, abs=1e-12)
        assert correlation.p == pytest.approx(expected_p, abs=1e-12)
        assert correlation.unweighted_r == pytest.approx(correlation.r, abs=1e-12)
        assert correlation.unweighted_p == pytest.approx(expected_p, abs=1e-12)
        assert correlation.n == 22

    def test_weighted_pearson_is_scale_invariant_in_weights(self, sector_sample):
        score_values, growth_values = sector_sample
        employment = np.linspace(1.0, 50.0, 22)
        correlation = weighted_pearson(score_values, growth_values, employment)
        rescaled_correlation = weighted_pearson(score_values, growth_values, employment * 1000)
        assert rescaled_correlation.r == pytest.approx(correlation.r, abs=1e-12)
        assert rescaled_correlation.p == pytest.approx(correlation.p, abs=1e-12)

    def test_weighted_pearson_weights_change_result(self):
        correlation = weighted_pearson([0, 1, 2, 3], [0, 1, 2, -3], [1, 1, 1, 0.01])
        assert correlation.r > 0.9
        assert correlation.unweighted_r < 0

    def test_weighted_pearson_drops_unusable_weights(self):
        correlation = weighted_pearson([0, 1, 2, 3, 4], [0, 2, 1, 9, 9], [1.0, 1.0, 1.0, float("nan"), 0.0])
        assert correlation.n == 3
        assert correlation.unweighted_r == pytest.approx(stats.pearsonr([0, 1, 2], [0, 2, 1])[0])

    def test_weighted_pearson_drops_negative_weights_and_missing_values(self):
        correlation = weighted_pearson([0, 1, 2, 3, float("nan")], [0, 2, 1, 9, 4], [1.0, 1.0, 1.0, -5.0, 1.0])
        assert correlation.n == 3

    def test_weighted_pearson_raises_when_too_few_or_constant(self):
        with pytest.raises(ValueError, match="at least 3"):
            weighted_pearson([0, 1, 2], [0, 1, 2], [1.0, 1.0, 0.0])
        with pytest.raises(ValueError, match="variance"):
            weighted_pearson([1, 1, 1, 1], [0, 1, 2, 3], [1.0, 2.0, 3.0, 4.0])

    def test_weighted_pearson_perfect_correlation_has_zero_p(self):
        correlation = weighted_pearson([0, 1, 2, 3], [0, 2, 4, 6], [1.0, 2.0, 3.0, 4.0])
        assert correlation.r == pytest.approx(1.0)
        assert correlation.p == pytest.approx(0.0, abs=1e-12)


class TestWeightedLinearFit:
    def test_weighted_linear_fit_equal_weights_matches_linregress(self, sector_sample):
        score_values, growth_values = sector_sample
        expected = stats.linregress(score_values, growth_values)
        fit = weighted_linear_fit(score_values, growth_values, np.full(22, 3.0))
        assert fit.slope == pytest.approx(expected.slope, abs=1e-10)
        assert fit.intercept == pytest.approx(expected.intercept, abs=1e-10)
        assert fit.std_error == pytest.approx(expected.stderr, abs=1e-10)
        assert fit.unweighted_slope == pytest.approx(expected.slope, abs=1e-10)
        residuals = growth_values - (expected.intercept + expected.slope * score_values)
        assert fit.residual_sd == pytest.approx(np.std(residuals, ddof=2), abs=1e-10)

    def test_weighted_linear_fit_follows_the_heavy_units(self):
        fit = weighted_linear_fit([0, 1, 2, 3], [0, 1, 2, -3], [1, 1, 1, 0.01])
        assert fit.slope > 0.8
        assert fit.unweighted_slope < 0

    def test_weighted_linear_fit_raises_when_too_few(self):
        with pytest.raises(ValueError, match="at least 3"):
            weighted_linear_fit([0, 1], [0, 1], [1.0, 1.0])


class TestStartEmploymentColumn:
    @pytest.mark.parametrize(
        ("growth_column", "expected_column"),
        [
            ("hist_emp_growth_2018_2019", "TOT_EMP_2018"),
            ("emp_growth_2023_2024", "TOT_EMP_2023"),
            ("wage_growth_2022_2023", "TOT_EMP_2022"),
            ("hist_wage_growth_2005_2006", "TOT_EMP_2005"),
            ("emp_growth_composite", "TOT_EMP_2022"),
            ("wage_growth_composite", "TOT_EMP_2022"),
            ("hist_emp_growth_pre_ai_1999_2022", "TOT_EMP_1999"),
            ("ss_emp_growth_2022_2023", "TOT_EMP_2022"),
            ("ss_wage_growth_composite", "TOT_EMP_2022"),
        ],
    )
    def test_start_employment_column(self, growth_column, expected_column):
        assert start_employment_column(growth_column) == expected_column

    @pytest.mark.parametrize("growth_column", ["occupation_exposure", "emp_growth_", "emp_growth_22_23", "TOT_EMP_2022"])
    def test_start_employment_column_rejects_unknown(self, growth_column):
        with pytest.raises(ValueError, match="growth column"):
            start_employment_column(growth_column)


class TestWeightedMean:
    def test_large_component_dominates(self):
        assert weighted_mean([0.0, 1.0], [1.0, 999.0]) == pytest.approx(0.999)

    def test_equal_weights_give_the_plain_mean(self):
        assert weighted_mean([1.0, 2.0, 6.0], [5.0, 5.0, 5.0]) == pytest.approx(3.0)

    def test_unusable_rows_are_dropped(self):
        assert weighted_mean([1.0, float("nan"), 3.0, 100.0], [1.0, 1.0, 1.0, 0.0]) == pytest.approx(2.0)

    def test_no_usable_rows_gives_nan(self):
        assert np.isnan(weighted_mean([1.0, 2.0], [0.0, float("nan")]))
