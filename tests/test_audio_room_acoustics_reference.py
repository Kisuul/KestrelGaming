"""Independent decay, observation, and exact time-split fixtures."""

from dataclasses import replace
from fractions import Fraction as F
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in ("audio-room-acoustics", "audio-oscilloscope"):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_oscilloscope import CaptureWindow, ScopeEpoch
from reference_room_acoustics import NoiseFloor, RoomPath, RoomProfile, analyze_room_acoustics


ORIGIN = 2**60 + 51
PATH = RoomPath("source A, orientation record", "receiver B, orientation record",
                "empty room, fixed levels", "125–250 Hz fixture", (125, 250))
FLOOR = NoiseFloor(F(1, 10_000), 10, "separate band floor")
CLEAN = tuple(math.sqrt(10**(-.01 * frame)) for frame in range(2400))
CONTAMINATED = tuple(math.sqrt(10**(-.01 * frame) + .0001) for frame in range(2400))
TWO_SLOPES = tuple(
    math.sqrt(10**(-.02 * frame) + .04 * 10**(-frame / 150))
    for frame in range(2400)
)


def profile_for(frames, *, at=ORIGIN, arrival_evidence="surveyed fixture arrival",
                tail_evidence="known synthetic tail", tail_qualified=True, **options):
    return RoomProfile(at, at + frames, arrival_evidence, tail_evidence, tail_qualified, **options)


def captures(samples, *, rate=1000, start=ORIGIN, chunk=509):
    epoch = ScopeEpoch("fixture-epoch", start, F(rate), "capture-clock", "filtered mic", "Pa/V", ("M",))
    return tuple(CaptureWindow(epoch, start + n, (tuple(samples[n:n + chunk]),))
                 for n in range(0, len(samples), chunk))


def analyze(samples, *, rate=1000, start=ORIGIN, profile=None, chunk=509, path=PATH):
    selected = profile_for(len(samples), at=start) if profile is None else profile
    return analyze_room_acoustics(captures(samples, rate=rate, start=start, chunk=chunk),
                                  channel="M", path=path, profile=selected)


class DecayTests(unittest.TestCase):
    def test_clean_decay_has_known_slope_at_each_range(self):
        result = analyze(CLEAN)
        for fit in (result.edt, result.t20, result.t30):
            with self.subTest(metric=fit.metric):
                self.assertEqual(fit.status, "qualified")
                self.assertAlmostEqual(float(fit.seconds), .6, places=11)
                self.assertAlmostEqual(float(fit.slope_db_per_second), -100, places=9)
                self.assertLess(fit.rms_residual_db, 1e-13)
                self.assertEqual(fit.fit_interval[1] - fit.fit_interval[0], fit.point_count)
        self.assertEqual(len(result.decay_db), 2400)
        self.assertEqual(result.decay_db[0], 0)
        self.assertEqual(result.observed_interval, (ORIGIN, ORIGIN + 2400))

    def test_two_slope_response_keeps_range_specific_fits(self):
        result = analyze(TWO_SLOPES)
        for fit, seconds in zip((result.edt, result.t20, result.t30), (.355469, .634134, .764818)):
            self.assertEqual(fit.status, "qualified")
            self.assertAlmostEqual(float(fit.seconds), seconds, delta=1e-6)
        self.assertLess(result.edt.seconds, result.t20.seconds)
        self.assertLess(result.t20.seconds, result.t30.seconds)
        self.assertGreater(result.t30.rms_residual_db, result.edt.rms_residual_db)

    def test_noise_floor_withholds_deeper_fits(self):
        result = analyze(CONTAMINATED, profile=profile_for(2400, noise=FLOOR))
        for fit, seconds in zip((result.edt, result.t20, result.t30), (.611572, 4.682822, 9.125637)):
            self.assertAlmostEqual(float(fit.diagnostic_seconds), seconds, delta=1e-6)
        self.assertEqual(result.edt.status, "qualified")
        self.assertEqual(result.t20.status, "noise_limited")
        self.assertEqual(result.t30.status, "noise_limited")
        self.assertIsNone(result.t20.seconds)
        self.assertIsNone(result.t30.seconds)

    def test_cropped_decay_can_cross_bounds_without_tail_qualification(self):
        result = analyze(CLEAN[:220], profile=profile_for(220, tail_qualified=False))
        self.assertLess(result.decay_db[-1], -35)
        self.assertAlmostEqual(float(result.t30.diagnostic_seconds), .444087, delta=1e-6)
        for fit in (result.edt, result.t20, result.t30):
            self.assertEqual(fit.status, "unqualified_tail")
            self.assertIsNone(fit.seconds)
        self.assertEqual(result.at_80_ms.status, "unqualified_tail")
        self.assertIsNone(result.at_80_ms.clarity_db)

    def test_usable_decay_end_does_not_crop_the_integrated_tail(self):
        profile = profile_for(2400, usable_decay_end_exclusive=ORIGIN + 205)
        result = analyze(CLEAN, profile=profile)
        self.assertEqual(result.decay_db, analyze(CLEAN).decay_db)
        self.assertEqual(result.edt.status, "qualified")
        for fit in (result.t20, result.t30):
            self.assertEqual(fit.status, "insufficient_usable_range")
            self.assertAlmostEqual(float(fit.diagnostic_seconds), .6, places=11)
            self.assertIsNone(fit.seconds)

    def test_both_bracketing_samples_must_be_usable(self):
        samples = (20, 2, 2, 2, 2, 1)
        baseline = analyze(samples)
        self.assertEqual(baseline.t20.status, "qualified")
        self.assertEqual(baseline.t20.fit_interval, (ORIGIN + 1, ORIGIN + 5))
        with_noise = analyze(samples, profile=profile_for(6, noise=NoiseFloor(F(2, 11), 10, "known floor")))
        self.assertEqual(with_noise.t20.status, "noise_limited")
        cut = analyze(samples, profile=profile_for(6, usable_decay_end_exclusive=ORIGIN + 5))
        self.assertEqual(cut.t20.status, "insufficient_usable_range")

    def test_exact_level_equality_and_minimum_point_count(self):
        result = analyze((3, 0, 1))
        self.assertEqual(result.edt.status, "qualified")
        self.assertEqual(result.edt.point_count, 3)
        self.assertEqual(result.edt.fit_interval, (ORIGIN, ORIGIN + 3))
        self.assertAlmostEqual(float(result.edt.seconds), .012)
        self.assertAlmostEqual(result.edt.fitted_levels_db[1], -10)
        short = analyze((3, 1))
        self.assertEqual(short.edt.status, "insufficient_fit_points")
        self.assertEqual(short.edt.point_count, 2)
        self.assertIsNone(short.edt.seconds)

    def test_zero_energy_tail_and_flat_plateau_do_not_complete_a_fit(self):
        pulse = analyze((1,) + (0,) * 179)
        self.assertEqual(pulse.edt.status, "range_unavailable")
        self.assertIsNone(pulse.decay_db[1])
        self.assertIsNone(pulse.edt.diagnostic_seconds)
        plateau = analyze((20, 0, 0, 0, 3, 1))
        self.assertEqual(plateau.t20.status, "nondecaying")
        self.assertEqual(plateau.t20.slope_db_per_second, 0)
        self.assertEqual(plateau.t20.point_count, 4)
        self.assertIsNone(plateau.t20.seconds)

    def test_noise_margin_equality_uses_the_tail_frame_count(self):
        equality = NoiseFloor(F(1, 6), 2, "known mean square")
        result = analyze((3, 0, 1), profile=profile_for(3, noise=equality))
        self.assertEqual(result.edt.status, "qualified")
        raised = replace(equality, mean_square=F(1, 6) + F(1, 1000))
        rejected = analyze((3, 0, 1), profile=profile_for(3, noise=raised))
        self.assertEqual(rejected.edt.status, "noise_limited")

    def test_gain_invariance_at_extreme_exponents_rescales_noise(self):
        baseline = analyze(CONTAMINATED, profile=profile_for(2400, noise=FLOOR))
        for exponent in (600, -600):
            with self.subTest(exponent=exponent):
                gain = math.ldexp(1.0, exponent)
                scaled = replace(FLOOR, mean_square=F(gain)**2 * FLOOR.mean_square)
                result = analyze(tuple(value * gain for value in CONTAMINATED),
                                 profile=profile_for(2400, noise=scaled))
                self.assertEqual(result.edt.status, "qualified")
                self.assertEqual(result.t20.status, "noise_limited")
                self.assertEqual(result.t30.status, "noise_limited")
                self.assertEqual(result.energy_sum, baseline.energy_sum * F(gain)**2)
                self.assertAlmostEqual(float(result.edt.seconds), float(baseline.edt.seconds), places=11)
                self.assertAlmostEqual(float(result.t30.diagnostic_seconds),
                                       float(baseline.t30.diagnostic_seconds), places=11)


class EnergySplitTests(unittest.TestCase):
    def test_integer_cutoff_sample_is_late(self):
        samples = (1,) + (0,) * 78 + (-.5, .5) + (0,) * 69
        result = analyze(samples)
        eighty = result.at_80_ms
        self.assertEqual(eighty.first_late_sample, ORIGIN + 80)
        self.assertEqual((eighty.early_energy, eighty.late_energy), (F(5, 4), F(1, 4)))
        self.assertAlmostEqual(eighty.clarity_db, 6.989700043, places=8)
        self.assertAlmostEqual(result.at_50_ms.clarity_db, 10 * math.log10(2))
        self.assertEqual(result.at_50_ms.early_fraction, F(2, 3))

    def test_fractional_cutoff_and_large_origin(self):
        samples = (1,) + (0,) * 550 + (-.5, .5) + (0,) * 647
        result = analyze(samples, rate=11025)
        fifty = result.at_50_ms
        self.assertEqual(fifty.first_late_sample, ORIGIN + 552)
        self.assertEqual((fifty.early_energy, fifty.late_energy), (F(5, 4), F(1, 4)))
        self.assertEqual(fifty.early_fraction, F(5, 6))
        self.assertAlmostEqual(fifty.clarity_db, 6.989700043, places=8)

        shifted = analyze(samples, rate=11025, start=ORIGIN + 137, chunk=377)
        self.assertEqual(shifted.at_50_ms.first_late_sample - fifty.first_late_sample, 137)
        self.assertEqual(shifted.at_50_ms.early_fraction, fifty.early_fraction)
        self.assertEqual(shifted.at_50_ms.clarity_db, fifty.clarity_db)

    def test_missing_late_support_is_distinct_from_measured_zero_energy(self):
        incomplete = analyze((1,) + (0,) * 79).at_80_ms
        self.assertEqual(incomplete.status, "insufficient_late_support")
        self.assertIsNone(incomplete.late_energy)
        self.assertIsNone(incomplete.early_fraction)
        complete = analyze((1,) + (0,) * 99).at_80_ms
        self.assertEqual(complete.status, "zero_late_energy")
        self.assertEqual(complete.late_energy, 0)
        self.assertEqual(complete.early_fraction, 1)
        self.assertIsNone(complete.clarity_db)

    def test_zero_early_and_zero_total_energy(self):
        late = analyze((0,) * 80 + (1,) + (0,) * 19).at_80_ms
        self.assertEqual(late.status, "zero_early_energy")
        self.assertEqual(late.early_energy, 0)
        self.assertEqual(late.early_fraction, 0)
        self.assertIsNone(late.clarity_db)
        silence = analyze((0,) * 100)
        self.assertEqual(silence.edt.status, "zero_energy")
        self.assertEqual(silence.at_50_ms.status, "zero_total_energy")
        self.assertIsNone(silence.at_50_ms.early_fraction)
        self.assertEqual(silence.decay_db, (None,) * 100)

    def test_energy_ratio_stays_finite_across_extreme_binary64_samples(self):
        largest = sys.float_info.max
        smallest = math.ulp(0.0)
        difference = 20 * (math.log10(largest) - math.log10(smallest))
        for early, late, expected in ((largest, smallest, difference), (smallest, largest, -difference)):
            with self.subTest(early=early):
                samples = (early,) + (0,) * 79 + (late,) + (0,) * 19
                split = analyze(samples).at_80_ms
                self.assertEqual(split.status, "qualified")
                self.assertEqual(split.early_energy, F(early)**2)
                self.assertEqual(split.late_energy, F(late)**2)
                self.assertEqual(split.early_fraction, F(early)**2 / (F(early)**2 + F(late)**2))
                self.assertAlmostEqual(split.clarity_db, expected, places=10)

    def test_split_noise_margin_checks_each_side(self):
        samples = (1,) + (0,) * 49 + (1,) + (0,) * 49
        floor = NoiseFloor(F(1, 550), 10, "known floor")
        at_equality = analyze(samples, profile=profile_for(100, noise=floor)).at_50_ms
        self.assertEqual(at_equality.status, "qualified")
        above = replace(floor, mean_square=F(1, 549))
        limited = analyze(samples, profile=profile_for(100, noise=above)).at_50_ms
        self.assertEqual(limited.status, "noise_limited")
        self.assertEqual((limited.early_energy, limited.late_energy), (1, 1))
        self.assertIsNone(limited.clarity_db)
        self.assertIsNone(limited.early_fraction)
        asymmetric_floor = NoiseFloor(F(1, 275), 10, "known floor")
        for early, late in ((1, 2), (2, 1)):
            with self.subTest(early=early, late=late):
                samples = (early,) + (0,) * 49 + (late,) + (0,) * 49
                split = analyze(samples, profile=profile_for(100, noise=asymmetric_floor)).at_50_ms
                self.assertEqual(split.status, "noise_limited")


class CaptureTests(unittest.TestCase):
    def test_partition_invariance_uses_long_capture_and_one_path(self):
        a = analyze(CLEAN, chunk=509)
        b = analyze(CLEAN, chunk=889)
        self.assertEqual(a, b)
        self.assertIs(a.path, PATH)
        self.assertEqual(a.channel, "M")
        self.assertEqual(a.epoch.units, "Pa/V")

    def test_only_integration_interval_supplies_energy(self):
        samples = (20, 10, 1) + (0,) * 78 + (-.5, .5) + (0,) * 69 + (20,)
        result = analyze(samples, start=ORIGIN-2, profile=profile_for(150), chunk=80)
        self.assertEqual(result.observed_interval, (ORIGIN-2, ORIGIN+151))
        self.assertEqual(result.energy_sum, F(3, 2))
        self.assertEqual(result.at_80_ms.early_energy, F(5, 4))
        self.assertEqual(result.at_80_ms.first_late_sample, ORIGIN + 80)

    def test_rejects_gaps_overlaps_and_epoch_change(self):
        first, second = captures((0,) * 200, chunk=100)
        cases = (
            (replace(second, start_sample=second.start_sample + 1), "gap or overlap"),
            (replace(second, start_sample=second.start_sample - 1), "gap or overlap"),
            (replace(second, epoch=replace(second.epoch, epoch_id="new-epoch")), "one capture epoch"),
        )
        for invalid, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                analyze_room_acoustics((first, invalid), channel="M", path=PATH, profile=profile_for(200))

    def test_rejects_missing_observation_bad_channel_and_invalid_band(self):
        with self.assertRaisesRegex(ValueError, "cover the arrival"):
            analyze(CLEAN[:100], profile=profile_for(101))
        with self.assertRaisesRegex(ValueError, "capture Nyquist"):
            analyze(CLEAN[:100], path=replace(PATH, band_hz=(200, 501)))
        with self.assertRaisesRegex(ValueError, "selected channel"):
            analyze_room_acoustics(captures((1, 0)), channel="other", path=PATH, profile=profile_for(2))

    def test_rejects_invalid_evidence_and_nonfinite_values(self):
        for data in ({"arrival_evidence": ""}, {"tail_evidence": " "}, {"noise": 1}, {"tail_qualified": 1},
                     {"usable_decay_end_exclusive": ORIGIN-1}, {"usable_decay_end_exclusive": ORIGIN + 3}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                profile_for(2, **data)
        with self.assertRaisesRegex(ValueError, "finite"):
            analyze((1, math.nan))
        with self.assertRaisesRegex(ValueError, "finite"):
            NoiseFloor(math.inf, 10, "record")
        with self.assertRaisesRegex(ValueError, "positive ratio"):
            NoiseFloor(0, 0, "record")
        with self.assertRaisesRegex(ValueError, "ordered"):
            replace(PATH, band_hz=(250, 125))
