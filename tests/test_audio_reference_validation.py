"""Exact checkpoint and independent spectrum fixtures for reference validation."""

from fractions import Fraction as F
from math import cos, fsum, inf, nan, tau
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in ("audio-reference-validation", "audio-power-spectral-density", "audio-fft-spectrum"):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_dft import one_sided_dft
from reference_psd import periodogram
from reference_validation import Checkpoint, MeasurementState, Tolerance, compare_checkpoints


START = 2**60 + 68
RATE = 16000
LINEAR = Tolerance(F(1, 10**14), 0)
FREQUENCY = Tolerance(F(1, 10**10), 0)
EVEN = (3.5, 0.5, -0.5, 0.5) * 2
EVEN_POWERS = (1, 0, 2, 0, F(1, 4))
EVEN_TOTAL = F(13, 4)


def spectrum_case(n, m, expected_bins, total, *, selected=None):
    bin_indices = tuple(range(m // 2 + 1)) if selected is None else selected
    return (
        Checkpoint("sample support", (START, START + n, n)),
        Checkpoint("channel order", ("FC",)),
        Checkpoint("FFT profile", (n, m, "rectangular", False)),
        Checkpoint("power unit", "V²"),
        Checkpoint("frequency grid", tuple(F(RATE * k, m) for k in range(m // 2 + 1)), FREQUENCY),
        Checkpoint("scored bin indices", bin_indices),
        Checkpoint("bin powers", expected_bins, LINEAR),
        Checkpoint("total power", total, LINEAR),
    )


def observe_spectrum(samples, m, *, detrend=False, selected=None):
    n = len(samples)
    grid, density = periodogram(list(samples), [1.0] * n, RATE, nfft=m, detrend_mean=detrend)
    bins = tuple(p * (RATE / m) for p in density)
    bin_indices = tuple(range(len(bins))) if selected is None else selected
    return {
        "sample support": (START, START+n, n),
        "channel order": ("FC",),
        "FFT profile": (n, m, "rectangular", False),
        "power unit": "V²",
        "frequency grid": tuple(grid),
        "scored bin indices": bin_indices,
        "bin powers": tuple(bins[i] for i in bin_indices),
        "total power": fsum(bins),
    }


class CheckpointTests(unittest.TestCase):
    def test_order_follows_the_case_and_preserves_the_first_failure(self):
        checkpoints = (
            Checkpoint("channel order", ("FL", "FR")),
            Checkpoint("power unit", "V²"),
            Checkpoint("total power", 1, LINEAR),
        )
        result = compare_checkpoints(checkpoints, {
            "total power": 2, "power unit": "V²/Hz", "channel order": ("FL", "FR"),
        })
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.matched_checkpoints, ("channel order",))
        self.assertEqual((result.first_divergence.checkpoint, result.first_divergence.kind),
                         ("power unit", "exact"))
        self.assertEqual((result.first_divergence.expected, result.first_divergence.observed),
                         ("V²", "V²/Hz"))

    def test_exact_ticks_do_not_collapse_above_binary64_integer_precision(self):
        self.assertEqual(float(START), float(START+1))
        check = (Checkpoint("tick", START+1),)
        self.assertEqual(compare_checkpoints(check, {"tick": START+1}).status, "passed")
        bad = compare_checkpoints(check, {"tick": START})
        self.assertEqual((bad.status, bad.first_divergence.kind), ("failed", "exact"))
        bad_type = compare_checkpoints(check, {"tick": float(START+1)})
        self.assertEqual((bad_type.status, bad_type.first_divergence.kind), ("failed", "type"))

    def test_ordered_shapes_do_not_drop_trailing_axes(self):
        points = (Checkpoint("layout", ("FL", "FR")),)
        reversed_layout = compare_checkpoints(points, {"layout": ("FR", "FL")}).first_divergence
        self.assertEqual((reversed_layout.kind, reversed_layout.component), ("exact", 0))
        for layout in (("FL",), ("FL", "FR", "LFE"), "FL", ["FL", "FR"]):
            with self.subTest(layout=layout):
                difference = compare_checkpoints(points, {"layout": layout}).first_divergence
                self.assertEqual(difference.kind, "shape")

    def test_exact_scalar_representation_and_sign_are_explicit(self):
        cases = ((0, False, "type"), (F(1, 2), 0.5, "type"),
                 (-0.0, 0.0, "exact"), (inf, -inf, "exact"))
        for expected, observed, kind in cases:
            with self.subTest(expected=expected, observed=observed):
                check = (Checkpoint("value", expected),)
                self.assertEqual(compare_checkpoints(check, {"value": expected}).status, "passed")
                bad = compare_checkpoints(check, {"value": observed})
                self.assertEqual((bad.status, bad.first_divergence.kind), ("failed", kind))
        numeric_zero = (Checkpoint("value", 0, Tolerance(0, 0)),)
        self.assertEqual(compare_checkpoints(numeric_zero, {"value": -0.0}).status, "passed")

    def test_expected_unavailability_observed_zero_and_missing_run(self):
        withheld = MeasurementState("unavailable", "missing input frame")
        expected = (Checkpoint("PSD", withheld),)
        self.assertEqual(compare_checkpoints(expected, {"PSD": withheld}).status, "passed")
        for observation in (0, None, MeasurementState("unavailable", "bad sample rate")):
            with self.subTest(observation=observation):
                result = compare_checkpoints(expected, {"PSD": observation})
                self.assertEqual((result.status, result.first_divergence.kind), ("failed", "state"))
        for observed, kind in (({}, "missing"), ({"PSD": MeasurementState("not_run", "file absent")}, "not_run")):
            with self.subTest(observed=observed):
                result = compare_checkpoints(expected, observed)
                self.assertEqual((result.status, result.first_divergence.kind), ("not_run", kind))
                self.assertEqual(result.matched_checkpoints, ())

    def test_absolute_zero_floor_is_inclusive(self):
        points = (Checkpoint("residual", 0, Tolerance(F(1,1000), F(1,1000))),)
        for observed, status in ((F("0.000999"), "passed"), (F("0.001"), "passed"),
                                 (F("0.001001"), "failed")):
            with self.subTest(observed=observed):
                result = compare_checkpoints(points, {"residual": observed})
                self.assertEqual(result.status, status)
                if status == "failed":
                    self.assertEqual(result.first_divergence.allowance, F(1,1000))
                    self.assertEqual(result.first_divergence.absolute_error, observed)

    def test_relative_allowance_uses_the_reference_value(self):
        limit = F("0.101")
        points = (Checkpoint("power", 100, Tolerance(F(".001"), F(".001"))),)
        for value, status in ((F("100.101"), "passed"), (F("99.899"), "passed"),
                              (F("100.10105"), "failed"), (F("100.102"), "failed")):
            with self.subTest(value=value):
                result = compare_checkpoints(points, {"power": value})
                self.assertEqual(result.status, status)
                if status == "failed":
                    self.assertEqual(result.first_divergence.allowance, limit)

    def test_finite_policy_rejects_nonfinite_values_and_nonnumeric_types(self):
        check = (Checkpoint("power", (0, 1), Tolerance(0, 0)),)
        for v, kind in ((inf, "nonfinite"), (-inf, "nonfinite"), (nan, "nonfinite"),
                        (True, "type"), ("1", "type")):
            with self.subTest(v=v):
                result = compare_checkpoints(check, {"power": (0,v)})
                self.assertEqual(result.status, "failed")
                self.assertEqual((result.first_divergence.kind, result.first_divergence.component), (kind,1))

    def test_extreme_finite_comparison_keeps_error_and_bound_distinct(self):
        high = 1e308
        point = Checkpoint("linear value", high, Tolerance(high, F(9,10)))
        result = compare_checkpoints((point,), {"linear value": -high})
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.first_divergence.absolute_error, 2 * F(high))
        self.assertEqual(result.first_divergence.allowance, F(19,10) * F(high))

    def test_missing_checkpoint_precedes_later_wrong_value(self):
        checks = (Checkpoint("clock", "input"), Checkpoint("support", 8), Checkpoint("value", 0))
        result = compare_checkpoints(checks, {"value": 1, "clock": "input"})
        self.assertEqual(result.status, "not_run")
        self.assertEqual(result.matched_checkpoints, ("clock",))
        self.assertEqual(result.first_divergence.checkpoint, "support")

    def test_reject_malformed_reference_cases(self):
        for expected, tolerance in ((nan,None), (inf,LINEAR), (((1,),),None),
                                    (MeasurementState("not_run","queued"),None),
                                    (MeasurementState("unavailable","gap"),LINEAR)):
            with self.subTest(expected=expected), self.assertRaises(ValueError):
                Checkpoint("reference", expected, tolerance)
        for invalid in ((-1,0), (nan,0), (1,inf), (False,0)):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                Tolerance(*invalid)
        with self.assertRaisesRegex(ValueError, "unique"):
            compare_checkpoints((Checkpoint("a",1), Checkpoint("a",2)), {"a":1})
        with self.assertRaisesRegex(ValueError, "1 to"):
            compare_checkpoints((), {})
        with self.assertRaisesRegex(ValueError, "reason"):
            MeasurementState("unavailable", "")


class SpectrumCases(unittest.TestCase):
    def test_even_anchor_checks_dft_and_calibrated_power(self):
        dft = one_sided_dft(list(EVEN), [1.0] * 8)
        expected = Checkpoint("real and imaginary ordinates", (8,0, 0,0, 8,0, 0,0, 4,0), LINEAR)
        observed = tuple(value for c in dft for value in (c.real, c.imag))
        self.assertEqual(compare_checkpoints((expected,), {expected.name: observed}).status, "passed")
        case = spectrum_case(8, 8, EVEN_POWERS, EVEN_TOTAL)
        report = compare_checkpoints(case, observe_spectrum(EVEN, 8))
        self.assertEqual(report.status, "passed")
        self.assertEqual(fsum(value**2 for value in EVEN), 26)
        self.assertEqual(sum(EVEN_POWERS), EVEN_TOTAL)

    def test_even_doubled_endpoints_fail_before_the_total(self):
        checks = spectrum_case(8, 8, EVEN_POWERS, EVEN_TOTAL)
        observed = observe_spectrum(EVEN, 8)
        mutated = (2, 0, 2, 0, F(1, 2))
        observed.update({"bin powers": mutated, "total power": sum(mutated)})
        self.assertEqual(observed["total power"], F(9,2))
        result = compare_checkpoints(checks, observed)
        self.assertEqual((result.first_divergence.checkpoint, result.first_divergence.component), ("bin powers",0))
        self.assertEqual(result.first_divergence.absolute_error, 1)
        self.assertNotIn("total power", result.matched_checkpoints)

    def test_odd_top_bin_is_paired_and_wrong_half_power_is_caught(self):
        samples = tuple(cos(tau * 4 * n/9) for n in range(9))
        check = spectrum_case(9, 9, (0,0,0,0,F(1,2)), F(1,2))
        observed = observe_spectrum(samples, 9)
        self.assertEqual(compare_checkpoints(check, observed).status, "passed")
        observed.update({"bin powers": (0,0,0,0,F(1,4)), "total power": F(1,4)})
        bad = compare_checkpoints(check, observed).first_divergence
        self.assertEqual((bad.checkpoint, bad.component, bad.absolute_error), ("bin powers",4,F(1,4)))

    def test_padding_preserves_total_power_and_moves_individual_bin_powers(self):
        shared = (0, 8, 16)
        checks = spectrum_case(8, 32, (F(1, 4), F(1, 2), F(1, 16)), EVEN_TOTAL, selected=shared)
        observed = observe_spectrum(EVEN, 32, selected=shared)
        self.assertEqual(compare_checkpoints(checks, observed).status, "passed")
        observed["bin powers"] = tuple(v/4 for v in observed["bin powers"])
        observed["total power"] /= 4
        self.assertAlmostEqual(observed["total power"], F(13,16), places=14)
        bad = compare_checkpoints(checks, observed).first_divergence
        self.assertEqual((bad.checkpoint, bad.component), ("bin powers",0))

    def test_a_hidden_detrend_changes_dc_and_the_total(self):
        checks = spectrum_case(8,8,EVEN_POWERS,EVEN_TOTAL)
        observed = observe_spectrum(EVEN,8,detrend=True)
        self.assertAlmostEqual(observed["total power"], F(9,4), places=14)
        bad = compare_checkpoints(checks, observed).first_divergence
        self.assertEqual((bad.checkpoint,bad.component), ("bin powers",0))

    def test_gain_property_accepts_a_scale_bug_that_the_anchor_rejects(self):
        correct_scaled = spectrum_case(8, 8, tuple(4*v for v in EVEN_POWERS), 13)
        observed = observe_spectrum(tuple(-2*x for x in EVEN),8)
        self.assertEqual(compare_checkpoints(correct_scaled, observed).status, "passed")
        wrong = (2,0,2,0,F(1,2))
        wrong_scaled = observe_spectrum(tuple(-2*x for x in EVEN),8)
        wrong_scaled.update({"bin powers": tuple(4*v for v in wrong), "total power": 18})
        gain_only = (Checkpoint("bin powers", tuple(4*v for v in wrong), LINEAR),
                     Checkpoint("total power", 4*sum(wrong), LINEAR))
        self.assertEqual(compare_checkpoints(gain_only, wrong_scaled).status, "passed")
        bad = compare_checkpoints(correct_scaled, wrong_scaled).first_divergence
        self.assertEqual((bad.checkpoint,bad.component), ("bin powers",0))

    def test_swapped_bins_can_pass_the_total_but_fail_the_ordered_check(self):
        checks = spectrum_case(8,8,EVEN_POWERS,EVEN_TOTAL)
        obs = observe_spectrum(EVEN,8)
        obs["bin powers"] = (2,0,1,0,F(1,4))
        obs["total power"] = sum(obs["bin powers"])
        self.assertEqual(compare_checkpoints(checks[-1:],obs).status, "passed")
        bad = compare_checkpoints(checks,obs).first_divergence
        self.assertEqual((bad.checkpoint,bad.component), ("bin powers",0))

    def test_missing_sample_and_captured_zero_have_different_support_and_results(self):
        missing = MeasurementState("unavailable", "incomplete sample support")
        requested = tuple(range(START, START+8))
        observed_samples = {k:sample for k,sample in zip(requested,EVEN) if k != START+2}
        missing_case = (Checkpoint("observed ticks", requested[:2]+requested[3:]),
                        Checkpoint("total power", missing))
        observed = {"observed ticks": tuple(observed_samples), "total power": missing}
        self.assertEqual(compare_checkpoints(missing_case,observed).status, "passed")
        observed["total power"] = 0
        self.assertEqual(compare_checkpoints(missing_case,observed).first_divergence.kind, "state")

        observed_samples[START+2] = 0
        zero_case = (Checkpoint("observed ticks", requested), Checkpoint("total power", F(103,32), LINEAR))
        zero_observed = observe_spectrum(tuple(observed_samples[k] for k in requested),8)
        zero_observed["observed ticks"] = tuple(sorted(observed_samples))
        self.assertEqual(compare_checkpoints(zero_case,zero_observed).status, "passed")
        self.assertEqual(compare_checkpoints(missing_case,zero_observed).first_divergence.checkpoint,
                         "observed ticks")
