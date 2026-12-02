"""Known LPC models and independent checks on formant candidates and support."""

from dataclasses import replace
from fractions import Fraction as F
from math import cos, exp, isclose, log, pi, sin
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in (
    "audio-formant-analysis", "audio-group-delay", "audio-phase-coherence",
    "audio-oscilloscope", "audio-tuning-analysis", "audio-pitch-tracking",
):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_formant_analysis import (
    FormantProfile, LPCFrameEvidence, LPCModel, PoleRoot, analyze_formants, sample_envelope,
)
from reference_oscilloscope import ScopeEpoch
from reference_tuning_analysis import TuningSupport


RATE = 16_000
CEILING = 4_000
ORIGIN = 2**60 + 61
KNOWN = ((550, 75), (1550, 110), (2600, 150))
PROFILE = FormantProfile((100, CEILING), (1, 1000), 1e-8)
EXACT_PROFILE = FormantProfile((0, RATE // 2), (0, 10_000_000), 0)


def quadratic(real, imag):
    return (1, -2 * real, real**2 + imag**2)


def known_model(pairs=KNOWN):
    coefficients = [1]
    roots = []
    for frequency, bandwidth in pairs:
        radius = exp(-pi * bandwidth / RATE)
        angle = 2 * pi * frequency / RATE
        real, imag = radius * cos(angle), radius * sin(angle)
        roots.extend((PoleRoot(real, imag), PoleRoot(real, -imag)))
        expanded = [0] * (len(coefficients) + 2)
        for i, value in enumerate(coefficients):
            for j, factor in enumerate(quadratic(real, imag)):
                expanded[i + j] += value * factor
        coefficients = expanded
    return LPCModel(coefficients, RATE, CEILING), tuple(roots)


def analyze(model, roots, profile=PROFILE, frame=None):
    return analyze_formants(model, roots, profile, solver_id="constructed roots", frame=frame)


def frame(rate=RATE, count=480, available=None, status="qualified"):
    epoch = ScopeEpoch("fit 61", ORIGIN, F(rate), "fit clock", "resampled mic", "PCM", ("voice",))
    end = ORIGIN + count
    support = TuningSupport(
        epoch, ORIGIN, end,
        end if available is None else ORIGIN + available,
        end + 11 if available is None else None,
        end + 18,
    )
    return LPCFrameEvidence(support, "voice", 48_000, "bandlimited resampling",
                            "rectangular", "off", "least squares", status)


def pair_model(real, imag):
    return LPCModel(quadratic(real, imag), RATE, RATE // 2), (PoleRoot(real, imag), PoleRoot(real, -imag))


class PoleConversionTests(unittest.TestCase):
    def test_known_model_damping_and_frequency(self):
        model, roots = known_model()
        result = analyze(model, roots[::-1])
        self.assertEqual(result.model_status, "verified")
        self.assertEqual(result.frame_status, "model_only")
        self.assertEqual(result.root_issues, ())
        self.assertLess(result.coefficient_error, 1e-13)
        self.assertEqual(len(result.poles), 6)
        self.assertEqual(len(result.candidates), 3)
        for candidate, (frequency, bandwidth) in zip(result.candidates, KNOWN, strict=True):
            self.assertAlmostEqual(candidate.frequency_hz, frequency, places=8)
            self.assertAlmostEqual(candidate.damping_bandwidth_hz, bandwidth, places=8)
            self.assertLess(candidate.scaled_residual, 1e-13)

    def test_use_fit_rate_in_both_conversions(self):
        model, roots = known_model()
        original = analyze(model, roots)
        half_rate = analyze(replace(model, analysis_rate_hz=8000), roots, frame=frame(rate=8000))
        self.assertEqual(half_rate.frame_status, "qualified")
        self.assertEqual(half_rate.frame.input_rate_hz, 48_000)
        self.assertEqual(len(half_rate.candidates), 3)
        for full, half in zip(original.candidates, half_rate.candidates, strict=True):
            self.assertEqual(half.frequency_hz, full.frequency_hz / 2)
            self.assertEqual(half.damping_bandwidth_hz, full.damping_bandwidth_hz / 2)

    def test_normalize_coefficients_without_changing_sign_convention(self):
        model, roots = pair_model(F(3, 10), F(2, 5))
        scaled = replace(model, coefficients=[-7 * a for a in model.coefficients])
        self.assertEqual(scaled.coefficients, model.coefficients)
        self.assertEqual(analyze(scaled, roots, EXACT_PROFILE).coefficient_error, 0)
        wrong_sign = replace(model, coefficients=(1, -model.coefficients[1], model.coefficients[2]))
        result = analyze(wrong_sign, roots, EXACT_PROFILE)
        self.assertEqual(result.model_status, "invalid_root_set")
        self.assertIn("root_residual", result.root_issues)

    def test_closed_frequency_and_bandwidth_intervals(self):
        model, roots = pair_model(F(0), F(9, 10))
        candidate, = analyze(model, roots, EXACT_PROFILE).candidates
        bandwidth = candidate.damping_bandwidth_hz
        edges = replace(EXACT_PROFILE, frequency_bounds_hz=(4000, 4000),
                        bandwidth_bounds_hz=(bandwidth, bandwidth))
        self.assertEqual(len(analyze(model, roots, edges).candidates), 1)
        above_frequency = replace(edges, frequency_bounds_hz=(4001, 5000))
        self.assertEqual(analyze(model, roots, above_frequency).poles[0].status, "outside_frequency_bounds")
        below_bandwidth = replace(edges, bandwidth_bounds_hz=(0, bandwidth / 2))
        result = analyze(model, roots, below_bandwidth)
        self.assertEqual(result.poles[0].status, "outside_bandwidth_bounds")
        self.assertEqual(result.candidates, ())

    def test_distinguish_near_unit_unit_and_unstable_models(self):
        for radius, model_status, pole_status in (
            (F(9_999_999, 10_000_000), "verified", "within_bounds"),
            (F(1), "marginal_model", "unit_radius"),
            (F(101, 100), "unstable_model", "unstable_radius"),
        ):
            with self.subTest(radius=radius):
                model, roots = pair_model(F(0), radius)
                result = analyze(model, roots, EXACT_PROFILE)
                self.assertEqual(result.model_status, model_status)
                self.assertEqual(result.poles[0].status, pole_status)
                self.assertEqual(result.poles[0].radius_squared, radius**2)
                if radius < 1:
                    candidate, = result.candidates
                    self.assertEqual(candidate.frequency_hz, 4000)
                    self.assertAlmostEqual(float(candidate.damping_bandwidth_hz), 0.0005092958431, places=12)
                else:
                    self.assertEqual(result.candidates, ())

    def test_keep_interior_angles_and_damping_at_numeric_limits(self):
        for height in (F(1, 10**400), F(3, 2**54), F(1, 2)):
            with self.subTest(height=height):
                positive_model, positive_roots = pair_model(F(1, 2), height)
                negative_model, negative_roots = pair_model(F(-1, 2), height)
                first, = analyze(positive_model, positive_roots, EXACT_PROFILE).candidates
                second, = analyze(negative_model, negative_roots, EXACT_PROFILE).candidates
                self.assertGreater(first.frequency_hz, 0)
                self.assertLess(first.frequency_hz, RATE // 4)
                self.assertGreater(second.frequency_hz, RATE // 4)
                self.assertLess(second.frequency_hz, RATE // 2)
                self.assertEqual(first.frequency_hz + second.frequency_hz, RATE // 2)
        for radius in (1 - F(1, 2**300), F(1, 2**2000)):
            with self.subTest(radius=radius):
                model, roots = pair_model(F(0), radius)
                candidate, = analyze(model, roots, EXACT_PROFILE).candidates
                self.assertGreater(candidate.damping_bandwidth_hz, 0)
        self.assertTrue(isclose(candidate.damping_bandwidth_hz, RATE * 2000 * log(2) / pi, rel_tol=1e-14))

    def test_keep_zero_and_real_roots_as_diagnostics(self):
        model = LPCModel((1, F(-1, 2), 0), RATE, CEILING)
        roots = (PoleRoot(0), PoleRoot(F(1, 2)))
        result = analyze(model, roots)
        self.assertEqual(result.model_status, "verified")
        self.assertEqual(tuple(p.status for p in result.poles), ("zero_root", "real_root"))
        self.assertTrue(all(p.scaled_residual == 0 and p.frequency_hz is None for p in result.poles))
        self.assertEqual(result.candidates, ())


class RootWitnessTests(unittest.TestCase):
    def test_reject_repeated_subset_even_when_all_residuals_pass(self):
        model, roots = known_model()
        result = analyze(model, roots[:2] * 3)
        self.assertTrue(all(p.scaled_residual <= PROFILE.root_tolerance for p in result.poles))
        self.assertEqual(result.root_issues, ("coefficient_mismatch",))
        self.assertEqual(result.model_status, "invalid_root_set")
        self.assertEqual(result.candidates, ())

    def test_report_count_residual_and_conjugate_failures(self):
        model, roots = known_model()
        missing = analyze(model, roots[:-1])
        self.assertEqual(missing.root_issues, ("root_count_mismatch", "unpaired_roots"))
        self.assertIsNone(missing.coefficient_error)
        self.assertEqual(len(missing.poles), 5)
        self.assertEqual(missing.candidates, ())
        wrong = analyze(model, (*roots[:5], PoleRoot(0)))
        self.assertEqual(wrong.root_issues, ("coefficient_mismatch", "root_residual", "unpaired_roots"))
        self.assertEqual(wrong.candidates, ())

    def test_match_close_conjugates_one_to_one(self):
        first, second = F(1, 2), F(5003, 10_000)
        model = LPCModel((1, 0, first**2 + second**2, 0, (first * second)**2), RATE, RATE // 2)
        roots = (PoleRoot(0, first), PoleRoot(0, second),
                 PoleRoot(0, F(-5002, 10_000)), PoleRoot(0, F(-4999, 10_000)))
        profile = replace(EXACT_PROFILE, root_tolerance=F(1, 4000))
        result = analyze(model, roots, profile)
        self.assertEqual(result.root_issues, ())
        self.assertEqual(len(result.candidates), 2)

    def test_preserve_a_true_repeated_pair(self):
        model = LPCModel((1, 0, F(1, 2), 0, F(1, 16)), RATE, RATE // 2)
        pair = (PoleRoot(0, F(1, 2)), PoleRoot(0, F(-1, 2)))
        result = analyze(model, pair * 2, EXACT_PROFILE)
        self.assertEqual(result.model_status, "verified")
        self.assertEqual(result.coefficient_error, 0)
        self.assertEqual(len(result.candidates), 2)

    def test_check_characteristic_polynomial_stability_independently(self):
        profile = replace(EXACT_PROFILE, root_tolerance=F(1, 10**8))
        near_unit = F(999_999_999, 10**9)
        almost = (PoleRoot(0, near_unit), PoleRoot(0, -near_unit))
        for square in (F(1), (1 + F(1, 10**9))**2):
            # The constant term passes the initial Schur step.
            model = LPCModel((1, 0, square + F(1, 4), 0, square / 4), RATE, RATE // 2)
            roots = (*almost, PoleRoot(0, F(1, 2)), PoleRoot(0, F(-1, 2)))
            result = analyze(model, roots, profile)
            self.assertEqual(result.root_issues, ())
            self.assertEqual(result.model_status, "coefficient_stability_failed")
            self.assertEqual(result.candidates, ())

    def test_one_bad_pole_withholds_other_candidates(self):
        model = LPCModel((1, -1, F(1, 4), F(-1, 4)), RATE, RATE // 2)
        roots = (PoleRoot(1), PoleRoot(0, F(1, 2)), PoleRoot(0, F(-1, 2)))
        result = analyze(model, roots, EXACT_PROFILE)
        self.assertEqual(result.model_status, "marginal_model")
        self.assertEqual(result.poles[1].status, "within_bounds")
        self.assertEqual(result.candidates, ())


class FrameAndEnvelopeTests(unittest.TestCase):
    def test_frame_timing_and_qualification(self):
        model, roots = known_model()
        fit_frame = frame()
        good = analyze(model, roots, frame=fit_frame)
        self.assertEqual(len(good.candidates), 3)
        self.assertEqual(good.frame_status, "qualified")
        support = good.frame.support
        self.assertEqual(support.center_sample_twice, ORIGIN * 2 + 479)
        self.assertEqual(support.ready_sample_exclusive, ORIGIN + 491)
        self.assertEqual(support.observed_release_sample_exclusive, ORIGIN + 498)
        for fit_frame, expected in (
            (frame(available=465), "frame_not_ready"),
            (frame(count=6), "insufficient_fit_support"),
            (frame(status="low_level"), "low_level"),
            (frame(status="sparse_excitation"), "sparse_excitation"),
            (frame(status="ill_conditioned"), "ill_conditioned"),
            (frame(status="unassessed"), "unassessed"),
        ):
            with self.subTest(expected=expected):
                result = analyze(model, roots, frame=fit_frame)
                self.assertEqual(result.frame_status, expected)
                self.assertEqual(result.model_status, "verified")
                self.assertEqual(result.candidates, ())
                self.assertEqual(result.poles, good.poles)

    def test_compare_broad_pole_and_envelope_peak(self):
        model, roots = known_model(((550, 600),))
        candidate, = analyze(model, roots).candidates
        power = sample_envelope(model, tuple(F(k, 4) for k in range(1600, 2401)))
        peak = max(power, key=lambda point: point.unit_gain_power)
        self.assertEqual(peak.frequency_hz, F(925, 2))
        self.assertAlmostEqual(candidate.frequency_hz, 550, places=8)
        self.assertAlmostEqual(candidate.damping_bandwidth_hz, 600, places=8)
        self.assertGreater(peak.unit_gain_power, sample_envelope(model, (550,))[0].unit_gain_power)

    def test_axes_and_denominator_null(self):
        marginal, _ = pair_model(F(0), F(1))
        samples = sample_envelope(marginal, [0, 4000, 8000])
        self.assertEqual(tuple(point.unit_gain_power for point in samples), (F(1, 4), None, F(1, 4)))
        stable, _ = pair_model(F(0), F(1, 2))
        samples = sample_envelope(stable, (0, 4000, 8000))
        self.assertEqual(tuple(point.unit_gain_power for point in samples), (F(16, 25), F(16, 9), F(16, 25)))

    def test_validate_domains_and_provenance(self):
        model, roots = known_model()
        for operation in (
            lambda: LPCModel((0, 1), RATE, CEILING),
            lambda: LPCModel([1] * 18, RATE, CEILING),
            lambda: LPCModel((1, 0), RATE, RATE),
            lambda: PoleRoot(float("nan")),
            lambda: FormantProfile((0, 100), (1, 10), -1e-8),
            lambda: analyze(model, roots, replace(PROFILE, frequency_bounds_hz=(0, CEILING + 1))),
            lambda: analyze(model, roots, frame=frame(rate=8000)),
            lambda: replace(frame(), channel_id="unavailable"),
            lambda: analyze_formants(model, roots, PROFILE, solver_id=" "),
            lambda: sample_envelope(model, (0, 0)),
            lambda: sample_envelope(model, (RATE // 2 + 1,)),
        ):
            with self.subTest(operation=operation):
                with self.assertRaises(ValueError):
                    operation()


if __name__ == "__main__":
    unittest.main()
