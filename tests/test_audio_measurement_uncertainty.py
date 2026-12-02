"""Fixtures for shared and partial covariance, repeat means, and coverage."""

from fractions import Fraction as F
from math import sqrt
from pathlib import Path
from sys import float_info
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in (
    "audio-measurement-uncertainty", "audio-reference-validation",
    "audio-stereo-correlation", "audio-oscilloscope", "audio-microphone-calibration",
    "audio-dropout-detection", "audio-envelope-dynamics", "audio-spl-metering",
    "audio-filter-design", "audio-rms-crest-factor", "audio-timebase-sync",
):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_measurement_uncertainty import Coverage, LinearInput, propagate_linear_uncertainty
from reference_microphone_calibration import UncertaintyTerm, combine_uncertainty


CAL = F("0.36")
VAR_A = F("0.04")
VAR_B = F("0.09")
PAIR = (LinearInput("level A", "dB", 1), LinearInput("level B", "dB", -1))


def pair_covariance(shared):
    return ((CAL + VAR_A, shared), (shared, CAL + VAR_B))


def propagate(covariance, inputs=PAIR, **kwargs):
    return propagate_linear_uncertainty(inputs, covariance, output_unit="dB", **kwargs)


class CalibrationFixtures(unittest.TestCase):
    def test_shared_partial_independent_and_negative_covariance(self):
        cases = (
            (CAL, F("0.13"), 0.3605551275463989),
            (CAL / 2, F("0.49"), 0.7),
            (0, F("0.85"), 0.9219544457292888),
            (-CAL / 2, F("1.21"), 1.1),
        )
        for shared, variance, standard in cases:
            with self.subTest(shared=shared):
                result = propagate(pair_covariance(shared))
                self.assertEqual(result.status, "evaluated")
                self.assertEqual(result.covariance, pair_covariance(shared))
                self.assertEqual(result.inputs, PAIR)
                self.assertEqual(result.variance, variance)
                self.assertAlmostEqual(result.standard_uncertainty, standard, places=14)
                self.assertIsNone(result.expanded_uncertainty)

    def test_factor_expands_the_standard_uncertainty_and_preserves_basis(self):
        coverage = Coverage(2, "documented reporting convention")
        result = propagate(pair_covariance(CAL), coverage=coverage)
        self.assertEqual(result.coverage, coverage)
        self.assertEqual(result.output_unit, "dB")
        self.assertEqual(result.variance, F(13, 100))
        self.assertAlmostEqual(result.expanded_uncertainty, 0.7211102550927978, places=14)

    def test_same_sign_sensitivities_reinforce_a_shared_component(self):
        summed = (PAIR[0], LinearInput("level B", "dB", 1))
        result = propagate(pair_covariance(CAL), inputs=summed)
        self.assertEqual(result.variance, F(157, 100))

    def test_singular_covariance_preserves_exact_cancellation(self):
        matrix = ((CAL, CAL), (CAL, CAL))
        difference = propagate(matrix, coverage=Coverage(2, "reporting convention"))
        self.assertEqual(difference.status, "evaluated")
        self.assertEqual((difference.variance, difference.standard_uncertainty,
                          difference.expanded_uncertainty), (0, 0, 0))
        summed = (PAIR[0], LinearInput("level B", "dB", 1))
        self.assertEqual(propagate(matrix, inputs=summed).variance, F(36, 25))

    def test_common_source_decomposition_agrees_with_microphone_budget(self):
        terms = (
            UncertaintyTerm("common calibration", F("0.6"), 1),
            UncertaintyTerm("common calibration", F("0.6"), -1),
            UncertaintyTerm("repeat A", F("0.2")),
            UncertaintyTerm("repeat B", F("0.3"), -1),
        )
        mic = combine_uncertainty(terms, coverage_factor=2, coverage_basis="declared factor")
        covariance = propagate(pair_covariance(CAL), coverage=Coverage(2, "declared factor"))
        self.assertAlmostEqual(mic.standard_db, covariance.standard_uncertainty, places=15)
        self.assertAlmostEqual(mic.expanded_db, covariance.expanded_uncertainty, places=15)

    def test_mixed_input_units_preserve_order_and_signed_sensitivities(self):
        inputs = (LinearInput("pressure", "Pa", 2), LinearInput("correction", "dB", -1))
        result = propagate(((1, 2), (2, 9)), inputs=inputs)
        self.assertEqual((result.inputs[0].unit, result.inputs[1].unit), ("Pa", "dB"))
        self.assertEqual(result.variance, 5)
        self.assertEqual(result.standard_uncertainty, sqrt(5))


class RepeatFixtures(unittest.TestCase):
    def test_mean_keeps_the_calibration_variance(self):
        n = 16
        repeat = F("0.16")
        inputs = tuple(LinearInput(f"reading {i}", "dB", F(1, n)) for i in range(n))
        matrix = tuple(tuple(CAL + (repeat if i == j else 0)
                             for j in range(n)) for i in range(n))
        independent_mistake = tuple(tuple(CAL + repeat if i == j else 0
                                          for j in range(n)) for i in range(n))
        exact = propagate(matrix, inputs=inputs)
        wrong = propagate(independent_mistake, inputs=inputs)
        self.assertEqual((exact.variance, wrong.variance), (F(37, 100), F(13, 400)))
        self.assertAlmostEqual(exact.standard_uncertainty, 0.6082762530298219, places=14)
        self.assertAlmostEqual(wrong.standard_uncertainty, 0.1802775637731995, places=14)

    def test_paired_means_only_reduce_the_independent_repeat_terms(self):
        n = 16
        inputs = tuple(LinearInput(f"reading {i}", "dB", F(1 if i < n else -1, n))
                       for i in range(2 * n))
        cases = (
            (CAL, F(13, 1600), 0.0901387818865997),
            (CAL / 2, F(589, 1600), 0.6067330549758422),
            (0, F(1165, 1600), 0.8533024082938027),
        )
        for shared, variance, standard in cases:
            with self.subTest(shared=shared):
                matrix = tuple(
                    tuple(
                        (CAL if i // n == j // n else shared)
                        + ((VAR_A if i < n else VAR_B) if i == j else 0)
                        for j in range(2 * n)
                    )
                    for i in range(2 * n)
                )
                result = propagate(matrix, inputs=inputs)
                self.assertEqual(result.variance, variance)
                self.assertAlmostEqual(result.standard_uncertainty, standard, places=12)


class MatrixFixtures(unittest.TestCase):
    def test_indefinite_matrix_can_have_valid_pairs_and_positive_selected_form(self):
        cross = F("0.9")
        matrix = ((1, cross, cross), (cross, 1, -cross), (cross, -cross, 1))
        inputs = tuple(LinearInput(name, "dB", sensitivity)
                       for name, sensitivity in (("a", 1), ("b", 0), ("c", 0)))
        for i in range(3):
            for j in range(i + 1, 3):
                self.assertEqual(propagate(((1, matrix[i][j]), (matrix[i][j], 1))).status, "evaluated")
        with self.assertRaisesRegex(ValueError, "positive semidefinite"):
            propagate(matrix, inputs=inputs)

    def test_nonzero_coupling_with_zero_diagonal_is_invalid(self):
        for second in (1, None):
            with self.subTest(second=second), self.assertRaisesRegex(ValueError, "positive semidefinite"):
                propagate(((0, F(1, 100)), (F(1, 100), second)))

    def test_a_valid_zero_pivot_can_precede_a_nonzero_singular_block(self):
        inputs = (LinearInput("zero", "dB", 0), *PAIR)
        result = propagate(((0, 0, 0), (0, 1, 1), (0, 1, 1)), inputs=inputs)
        self.assertEqual((result.status, result.variance, result.standard_uncertainty), ("evaluated", 0, 0))

    def test_a_positive_initial_diagonal_can_produce_a_zero_pivot_with_coupling(self):
        matrix = ((1, 1, 0), (1, 1, F(1, 2)), (0, F(1, 2), 1))
        inputs = (*PAIR, LinearInput("third", "dB", 0))
        with self.assertRaisesRegex(ValueError, "positive semidefinite"):
            propagate(matrix, inputs=inputs)

    def test_missing_entries_remain_visible_and_distinct_from_explicit_zero(self):
        missing = propagate(pair_covariance(None), coverage=Coverage(2, "declared factor"))
        self.assertEqual(missing.status, "incomplete_covariance")
        self.assertEqual(missing.missing_covariances, (("level A", "level B"),))
        self.assertEqual((missing.variance, missing.standard_uncertainty, missing.expanded_uncertainty),
                         (None, None, None))
        complete = propagate(pair_covariance(0))
        self.assertEqual((complete.status, complete.missing_covariances, complete.variance),
                         ("evaluated", (), F("0.85")))

    def test_missing_variance_stays_visible_even_with_zero_sensitivity(self):
        inputs = (PAIR[0], LinearInput("level B", "dB", 0))
        result = propagate(((1, 0), (0, None)), inputs=inputs)
        self.assertEqual(result.status, "incomplete_covariance")
        self.assertEqual(result.missing_covariances, (("level B", "level B"),))

    def test_invalid_matrix_shape_symmetry_and_entries_fail(self):
        matrices = (
            (((1, 0),), "square"),
            (((1, 0), (0,)), "square"),
            (((1, None), (0, 1)), "symmetric"),
            (((1, F(1, 3)), (F(1, 4), 1)), "symmetric"),
            (((1, 0), (0, -1)), "nonnegative"),
            (((1, float("inf")), (float("inf"), 1)), "finite"),
            (((1, False), (False, 1)), "finite"),
            (((1, 2), (2, 1)), "positive semidefinite"),
        )
        for matrix, error in matrices:
            with self.subTest(matrix=matrix), self.assertRaisesRegex(ValueError, error):
                propagate(matrix)

    def test_reject_invalid_inputs_units_and_coverage(self):
        for name, unit, value in (("", "dB", 1), ("a", "", 1), ("a", "dB", float("nan")), ("a", "dB", True)):
            with self.subTest(name=name, unit=unit, value=value), self.assertRaises(ValueError):
                LinearInput(name, unit, value)
        for factor, basis in ((0, "declared"), (-1, "declared"), (float("inf"), "declared"), (2, "")):
            with self.subTest(factor=factor, basis=basis), self.assertRaises(ValueError):
                Coverage(factor, basis)
        with self.assertRaisesRegex(ValueError, "unique"):
            propagate(((1, 0), (0, 1)), inputs=(PAIR[0], PAIR[0]))
        with self.assertRaisesRegex(ValueError, "1 to"):
            propagate((), inputs=())
        with self.assertRaisesRegex(ValueError, "output unit"):
            propagate_linear_uncertainty(PAIR, pair_covariance(0), output_unit="")


class NumericFixtures(unittest.TestCase):
    def test_large_covariance_has_a_representable_root(self):
        peak = F(float_info.max)
        result = propagate(((peak**2,),), inputs=PAIR[:1])
        self.assertEqual(result.variance, peak**2)
        self.assertEqual(result.standard_uncertainty, float_info.max)
        with self.assertRaisesRegex(ValueError, "expanded uncertainty exceeds"):
            propagate(((peak**2,),), inputs=PAIR[:1], coverage=Coverage(2, "declared factor"))
        with self.assertRaisesRegex(ValueError, "standard uncertainty exceeds"):
            propagate(((2 * peak**2,),), inputs=PAIR[:1])

    def test_positive_underflow_is_distinct_from_exact_zero(self):
        with self.assertRaisesRegex(ValueError, "rounds to zero"):
            propagate(((F(1, 2**2150),),), inputs=PAIR[:1])
        exact = propagate(((F(1, 2**2148),),), inputs=PAIR[:1])
        self.assertEqual(exact.standard_uncertainty, float.fromhex("0x0.0000000000001p-1022"))

    def test_expansion_uses_variance_before_binary64_rounding(self):
        result = propagate(((F(1, 2**2149),),), inputs=PAIR[:1], coverage=Coverage(2, "declared factor"))
        tiny = float.fromhex("0x0.0000000000001p-1022")
        self.assertEqual(result.standard_uncertainty, tiny)
        self.assertEqual(result.expanded_uncertainty, tiny)
