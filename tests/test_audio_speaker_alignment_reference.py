"""Independent coherent-sum, timing, and support fixtures."""

from cmath import exp
from dataclasses import replace
from fractions import Fraction as F
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in ("audio-speaker-alignment", "audio-transfer-response", "audio-group-delay",
              "audio-phase-coherence", "audio-oscilloscope"):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_group_delay import TransferProvenance, TransferSample
from reference_speaker_alignment import (
    AlignmentProfile, AlignmentSetting, BranchTrace, MeasurementBasis, PositionPair,
    compare_alignments, compare_combined,
)


RATE = F(48_000)
GRID = (50, 100, 150)
ORIGIN = 2**60 + 27
ORIGINAL = AlignmentSetting()
INVERTED = AlignmentSetting(polarity_b=-1)
ALIGNED = AlignmentSetting(delay_a_samples=240)
SEAT = MeasurementBasis("seat-1", "crossover setup A", "loopback anchor", "matched taper",
                        (-16, 704), RATE, "Pa/V")


def fixture_profile(*, positions=("seat-1",), frequencies=GRID, gains=(1, 1), step=1,
                    budget=480, minimum=0, tolerance=F(1, 10**12)):
    return AlignmentProfile(positions, frequencies, RATE, gains, step, budget, minimum, tolerance)


def trace(branch, values, *, basis=SEAT, advance=0, frequencies=GRID):
    start = ORIGIN + {"main": 0, "sub": 1000, "combined": 2000}[branch]
    prov = TransferProvenance("drive", "microphone " + basis.position_id, "interface clock",
                              "shot " + branch, (start, start + 800), (start, start + 800))
    points = tuple(TransferSample(f, re, im, True) for f, (re, im) in zip(frequencies, values))
    return BranchTrace(branch, basis, prov, start + 16, points, advance)


def pure_pair(late=240, *, seat="seat-1"):
    basis = replace(SEAT, position_id=seat)
    if late == 240:
        values = ((0, -1), (-1, 0), (0, 1))
    else:
        rotations = (exp(-2j * math.pi * float(F(f * late, 48_000))) for f in GRID)
        values = tuple((value.real, value.imag) for value in rotations)
    return PositionPair(trace("main", ((1, 0),) * 3, basis=basis), trace("sub", values, basis=basis))


def response(point):
    return point.response.real, point.response.imag


class CoherentSumTests(unittest.TestCase):
    def test_exact_axes_and_band_ranking(self):
        result = compare_alignments((pure_pair(),), (ORIGINAL, INVERTED, ALIGNED), profile=fixture_profile())
        self.assertEqual(result.status, "ranked")
        expected = (
            ((1, -1), (0, 0), (1, 1)),
            ((1, 1), (2, 0), (1, -1)),
            ((0, -2), (-2, 0), (0, 2)),
        )
        self.assertEqual(tuple(tuple(map(response, row.positions[0].bins)) for row in result.candidates), expected)
        self.assertEqual(tuple(row.worst_power_fraction for row in result.candidates), (0, .5, 1))
        self.assertEqual(tuple(row.setting for row in result.contenders), (ALIGNED,))
        weakest = result.candidates[0].positions[0].weakest_supported_bin
        self.assertEqual((weakest.frequency_hz, weakest.status, weakest.power_fraction), (100, "qualified", 0))

    def test_one_frequency_preserves_gain_tie_and_opposite_phase(self):
        result = compare_alignments((pure_pair(),), (INVERTED, ALIGNED),
                                    profile=fixture_profile(frequencies=(100,), tolerance=0))
        self.assertEqual(tuple(row.setting for row in result.contenders), (INVERTED, ALIGNED))
        observed = [response(candidate.positions[0].bins[0]) for candidate in result.contenders]
        self.assertEqual(observed, [(2, 0), (-2, 0)])

    def test_two_positions_share_the_best_of_three_delays(self):
        pairs = pure_pair(192), pure_pair(288, seat="seat-2")
        settings = tuple(AlignmentSetting(delay) for delay in (192, 240, 288))
        result = compare_alignments(pairs, settings, profile=fixture_profile(positions=("seat-1", "seat-2")))
        self.assertEqual(tuple(row.setting for row in result.contenders), (settings[1],))
        for candidate, expected in zip(result.candidates, (.345491503, .793892626, .345491503)):
            self.assertAlmostEqual(candidate.worst_power_fraction, expected, delta=1e-9)
        for position in result.contenders[0].positions:
            self.assertEqual(position.weakest_supported_bin.frequency_hz, 150)
            self.assertAlmostEqual(position.bins[1].response.magnitude, 1.902113033, delta=1e-9)
        first = result.candidates[0].positions
        self.assertGreater(first[0].weakest_supported_bin.power_fraction,
                           first[1].weakest_supported_bin.power_fraction)

    def test_unequal_fixed_gains_keep_predicted_amplitude(self):
        result = compare_alignments((pure_pair(),), (ORIGINAL, ALIGNED),
                                    profile=fixture_profile(frequencies=(100,), gains=(1, F(1, 2))))
        a, b = (row.positions[0].bins[0] for row in result.candidates)
        self.assertEqual((response(a), response(b)), ((F(1, 2), 0), (F(-3, 2), 0)))
        self.assertAlmostEqual(a.power_fraction, 1/9)
        self.assertEqual(b.power_fraction, 1)
        self.assertEqual(result.contenders[0].profile.gains, (1, F(1, 2)))

    def test_score_tolerance_reports_every_contender(self):
        settings = ORIGINAL, INVERTED, ALIGNED
        result = compare_alignments((pure_pair(),), settings, profile=fixture_profile(tolerance=F(1, 2)))
        self.assertEqual(tuple(row.setting for row in result.contenders), (INVERTED, ALIGNED))
        narrow = compare_alignments((pure_pair(),), settings, profile=fixture_profile(tolerance=F(499, 1000)))
        self.assertEqual(tuple(row.setting for row in narrow.contenders), (ALIGNED,))

    def test_scaled_power_fraction_handles_finite_extremes(self):
        for value in (sys.float_info.max, math.ulp(0.0)):
            with self.subTest(value=value):
                a = trace("main", ((value, 0),), frequencies=(50,))
                b = trace("sub", ((0, value),), frequencies=(50,))
                case = compare_alignments((PositionPair(a, b),), (ORIGINAL,),
                                          profile=fixture_profile(frequencies=(50,)))
                point = case.contenders[0].positions[0].bins[0]
                self.assertEqual(response(point), (F(value), F(value)))
                self.assertEqual(point.response.magnitude_squared, 2 * F(value)**2)
                self.assertEqual(point.power_fraction, .5)


class TimingTests(unittest.TestCase):
    def test_restore_advance_once_and_keep_original_take_intervals(self):
        pair = pure_pair()
        samples = tuple(replace(point, real=1, imag=0) for point in pair.b.samples)
        shifted = replace(pair.b, samples=samples, advance_samples=240)
        actual = PositionPair(pair.a, shifted)
        observed = compare_alignments((actual,), (ORIGINAL, ALIGNED), profile=fixture_profile())
        expected = compare_alignments((pair,), (ORIGINAL, ALIGNED), profile=fixture_profile())
        self.assertEqual(tuple(item.positions[0].bins for item in observed.candidates),
                         tuple(item.positions[0].bins for item in expected.candidates))
        retained = observed.candidates[0].positions[0].measured_pair
        self.assertNotEqual(retained.a.provenance.epoch_id, retained.b.provenance.epoch_id)
        self.assertEqual(retained.b.provenance.measurement_interval, (ORIGIN+1000, ORIGIN+1800))

    def test_fractional_and_negative_advances_restore_quadrature(self):
        frequencies = (16000,)
        reference = trace("main", ((1, 0),), frequencies=frequencies)
        for advance, sign in ((F(3, 4), 1), (F(-3, 4), -1)):
            shifted = trace("sub", ((0, sign),), frequencies=frequencies, advance=advance)
            result = compare_alignments((PositionPair(reference, shifted),), (ORIGINAL,),
                                        profile=fixture_profile(frequencies=frequencies))
            self.assertEqual(response(result.contenders[0].positions[0].bins[0]), (2, 0))

    def test_common_delay_rotates_sum_and_consumes_latency(self):
        shifted = AlignmentSetting(336, 96)
        result = compare_alignments((pure_pair(),), (ALIGNED, shifted), profile=fixture_profile())
        before, after = result.candidates
        self.assertEqual(tuple(row.setting for row in result.contenders), (ALIGNED, shifted))
        self.assertEqual(after.added_delays_seconds, (F(7, 1000), F(2, 1000)))
        for first, second in zip(before.positions[0].bins, after.positions[0].bins):
            expected = complex(*response(first)) * exp(-2j * math.pi * float(first.frequency_hz) * .002)
            self.assertAlmostEqual(abs(complex(*response(second)) - expected), 0, delta=1e-15)
            self.assertAlmostEqual(second.power_fraction, first.power_fraction, delta=1e-15)

    def test_modulo_reduction_retains_phase_at_large_frame_counts(self):
        delay = 960 * 2**60 + 240
        settings = ALIGNED, AlignmentSetting(delay)
        result = compare_alignments((pure_pair(),), settings, profile=fixture_profile(budget=delay))
        self.assertEqual(result.candidates[1].positions[0].bins, result.candidates[0].positions[0].bins)
        self.assertEqual(result.candidates[1].added_delays_seconds[0], F(delay, 48_000))

    def test_tiny_near_axis_term_stays_visible_after_cancellation(self):
        sub_step = F(1, 2**1100)
        level = 2**500
        main = trace("main", ((level, 0),), frequencies=(100,))
        for baseline, sub_level, sign in ((0, -level, 1), (240, level, 1), (240, level, -1)):
            delta = sign * sub_step
            sub = trace("sub", ((sub_level, 0),), frequencies=(100,))
            setting = AlignmentSetting(delay_b_samples=baseline+delta)
            report = compare_alignments((PositionPair(main, sub),), (setting,),
                                        profile=fixture_profile(frequencies=(100,), step=sub_step))
            real, imaginary = response(report.contenders[0].positions[0].bins[0])
            expected = float(F(level) * F(1, 480) * delta) * math.tau
            self.assertEqual(real, 0)
            self.assertTrue(math.isclose(float(imaginary), expected, rel_tol=1e-15))
            self.assertNotEqual(imaginary, 0)


class SupportTests(unittest.TestCase):
    def test_missing_bin_withholds_ranking_and_retains_supported_null(self):
        first = pure_pair()
        second = pure_pair(seat="seat-2")
        incomplete = PositionPair(second.a, replace(second.b, samples=second.b.samples[:-1]))
        report = compare_alignments((first, incomplete), (ORIGINAL, ALIGNED),
                                    profile=fixture_profile(positions=("seat-1", "seat-2")))
        self.assertEqual(report.status, "insufficient_support")
        self.assertEqual(report.contenders, ())
        for item in report.candidates:
            self.assertIsNone(item.worst_power_fraction)
            self.assertEqual(item.positions[1].bins[2].status, "missing_bin")
            self.assertEqual(item.positions[1].bins[1].status, "qualified")
        point = report.candidates[0].positions[0].bins[1]
        self.assertEqual((response(point), point.status, point.power_fraction), ((0, 0), "qualified", 0))

    def test_missing_seat_has_explicit_status_for_every_required_bin(self):
        report = compare_alignments((pure_pair(),), (ALIGNED,),
                                    profile=fixture_profile(positions=("seat-1", "seat-2")))
        missing = report.candidates[0].positions[1]
        self.assertIsNone(missing.measured_pair)
        self.assertIsNone(missing.weakest_supported_bin)
        self.assertEqual(tuple(p.status for p in missing.bins), ("missing_position",) * 3)
        self.assertEqual(report.status, "insufficient_support")

    def test_branch_quality_and_zero_branch_are_distinct(self):
        pair = pure_pair()
        unavailable = replace(pair.b.samples[0], usable=False)
        zero = replace(pair.b.samples[1], real=0, imag=0)
        degraded = PositionPair(pair.a, replace(pair.b, samples=(unavailable, zero, pair.b.samples[2])))
        result = compare_alignments((degraded,), (ORIGINAL,), profile=fixture_profile())
        self.assertEqual(tuple(point.status for point in result.candidates[0].positions[0].bins),
                         ("unqualified_branch", "weak_branch", "qualified"))
        self.assertFalse(result.contenders)

    def test_floor_checks_adjusted_level_and_includes_equality(self):
        accepted = fixture_profile(gains=(1, F(1, 2)), minimum=F(1, 2))
        result = compare_alignments((pure_pair(),), (ALIGNED,), profile=accepted)
        self.assertEqual(result.status, "ranked")
        rejected = replace(accepted, minimum_branch_magnitude=F(501, 1000))
        result = compare_alignments((pure_pair(),), (ALIGNED,), profile=rejected)
        self.assertEqual(result.status, "insufficient_support")
        self.assertEqual(tuple(p.status for p in result.candidates[0].positions[0].bins), ("weak_branch",) * 3)

    def test_pair_validates_common_window_clock_and_reference_tap(self):
        pair = pure_pair()
        for change in ({"timing_reference": "another anchor"}, {"window_offsets": (0, 720)},
                       {"window_id": "new taper"}, {"units": "different units"}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "must share"):
                PositionPair(pair.a, replace(pair.b, basis=replace(pair.b.basis, **change)))
        for change in ({"clock_domain": "different clock"}, {"reference_tap": "after crossover"},
                       {"measurement_tap": "other receiver"}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "must share"):
                PositionPair(pair.a, replace(pair.b, provenance=replace(pair.b.provenance, **change)))

    def test_anchor_and_window_use_absolute_half_open_support(self):
        item = pure_pair().a
        exact_interval = (ORIGIN, ORIGIN + 720)
        cropped = replace(item, provenance=replace(item.provenance, measurement_interval=exact_interval))
        self.assertEqual(cropped.reference_sample, ORIGIN + 16)
        for shifted in ((ORIGIN + 1, ORIGIN + 721), (ORIGIN - 1, ORIGIN + 719)):
            with self.subTest(shifted=shifted), self.assertRaisesRegex(ValueError, "cover the declared window"):
                replace(item, provenance=replace(item.provenance, measurement_interval=shifted))
        with self.assertRaisesRegex(ValueError, "observed reference interval"):
            replace(item, reference_sample=item.provenance.reference_interval[1])

    def test_required_positions_share_branch_order_and_setup(self):
        first, second = pure_pair(), pure_pair(seat="seat-2")
        profile = fixture_profile(positions=("seat-1", "seat-2"))
        with self.assertRaisesRegex(ValueError, "same branches"):
            compare_alignments((first, PositionPair(second.b, second.a)), (ALIGNED,), profile=profile)
        with self.assertRaisesRegex(ValueError, "occur once"):
            compare_alignments((first, first), (ALIGNED,), profile=profile)

    def test_invalid_support_delay_grid_gains_and_tolerance(self):
        original = fixture_profile()
        for edit in ({"delay_step_samples": 0}, {"gains": (1, 0)}, {"frequencies_hz": (0, 50)},
                     {"frequencies_hz": (100, 50)}, {"score_tolerance": 2}, {"positions": ()}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                replace(original, **edit)
        for delay in (F(1, 4), 481):
            with self.subTest(delay=delay), self.assertRaisesRegex(ValueError, "budget and control step"):
                compare_alignments((pure_pair(),), (AlignmentSetting(delay_b_samples=delay),),
                                   profile=replace(original, delay_step_samples=F(1, 2)))
        for args in ((-1, 0, 1), (0, 0, True), (0, 0, 0)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                AlignmentSetting(*args)
        with self.assertRaisesRegex(ValueError, "cover the declared window"):
            item = pure_pair().a
            replace(item, provenance=replace(item.provenance, measurement_interval=(10, 11)))


class RemeasurementTests(unittest.TestCase):
    def test_remeasure_uses_signed_residual_and_restores_combined_advance(self):
        run = compare_alignments((pure_pair(),), (ALIGNED,), profile=fixture_profile(frequencies=(100,)))
        measured = trace("combined", ((1.875, 0),), frequencies=(100,), advance=240)
        row, = compare_combined(run.contenders[0], measured, applied_setting=ALIGNED, applied_gains=(1, 1))
        self.assertEqual((row.predicted.real, row.observed.real, row.residual.real), (-2, F(-15, 8), F(1, 8)))
        self.assertEqual(row.residual.imag, 0)

    def test_combined_zero_is_valid_and_missing_observations_remain_empty(self):
        result = compare_alignments((pure_pair(),), (ORIGINAL,), profile=fixture_profile())
        measured = trace("combined", ((0, 0),), frequencies=(100,))
        rows = compare_combined(result.contenders[0], measured, applied_setting=ORIGINAL, applied_gains=(1, 1))
        self.assertIsNone(rows[0].observed)
        self.assertIsNone(rows[0].residual)
        self.assertEqual(rows[1].observed.magnitude_squared, 0)
        self.assertEqual(rows[1].residual.magnitude_squared, 0)
        self.assertIsNone(rows[2].residual)

    def test_remeasure_rejects_mismatched_controls_and_reference(self):
        result = compare_alignments((pure_pair(),), (ALIGNED,), profile=fixture_profile())
        item = result.contenders[0]
        measured = trace("combined", ((0, -2), (-2, 0), (0, 2)))
        for setting, gains in ((ORIGINAL, (1, 1)), (ALIGNED, (1, 2))):
            with self.subTest(setting=setting, gains=gains), self.assertRaisesRegex(ValueError, "controls"):
                compare_combined(item, measured, applied_setting=setting, applied_gains=gains)
        changed = replace(measured, provenance=replace(measured.provenance, reference_tap="different"))
        with self.assertRaisesRegex(ValueError, "must share"):
            compare_combined(item, changed, applied_setting=ALIGNED, applied_gains=(1, 1))
