"""Independent sample, excitation mask, and linear-support fixtures."""

from cmath import exp
from dataclasses import replace
from fractions import Fraction as F
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in ("audio-impulse-response", "audio-phase-coherence", "audio-oscilloscope"):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_impulse_response import ImpulseProfile, TimingCorrection, measure_impulse_response
from reference_oscilloscope import CaptureWindow, ScopeAcquisition, ScopeEpoch


ORIGIN = 2**53 + 11
RATE = F(48_000)
REFERENCE = ScopeEpoch("one-pass", ORIGIN - 8, RATE, "audio-clock", "drive", "V", ("drive",))
MEASUREMENT = ScopeEpoch("one-pass", ORIGIN - 8, RATE, "audio-clock", "microphone", "Pa", ("mic",))
STIMULUS = (1, .25, -.125, .0625)
OBSERVATION = (0,) * 19 + (.25, .0625, -.03125, .015625) + (0,) * 18 + (-.5, -.125, .0625, -.03125)
TAPS = (0,) * 19 + (.25,) + (0,) * 21 + (-.5,)
LINEAR_PROFILE = ImpulseProfile(42, F(1, 8), transform_length=64)


def measure(source, capture, profile, *, response_start=ORIGIN, output_epoch=MEASUREMENT):
    return measure_impulse_response(
        CaptureWindow(REFERENCE, ORIGIN, (tuple(source),)),
        CaptureWindow(output_epoch, response_start, (tuple(capture),)),
        excitation_channel="drive", response_channel="mic", profile=profile,
    )


class LinearCaptureTests(unittest.TestCase):
    def test_two_arrivals_on_full_linear_support(self):
        result = measure(STIMULUS, OBSERVATION, LINEAR_PROFILE)
        self.assertEqual(result.analyzed_response_interval, (ORIGIN, ORIGIN + 45))
        self.assertEqual(len(result.taps), 42)
        self.assertLess(max(abs(got - wanted) for got, wanted in zip(result.taps, TAPS)), 1e-12)
        self.assertEqual(result.first_arrival.observed_sample, ORIGIN + 19)
        self.assertEqual(result.strongest_peak.observed_sample, ORIGIN + 41)
        self.assertGreater(result.first_arrival.signed_amplitude, 0)
        self.assertLess(result.strongest_peak.signed_amplitude, 0)
        self.assertEqual(result.first_arrival.corrected_delay_seconds, F(19, 48_000))
        self.assertEqual(result.valid_bin_mask, (True,) * 33)
        self.assertLess(max(map(abs, result.residual)), 1e-12)

    def test_phase_and_unnormalized_grid_against_two_tap_formula(self):
        result = measure(STIMULUS, OBSERVATION, LINEAR_PROFILE)
        for index, point in enumerate(result.bins):
            with self.subTest(index=index):
                expected = .25 * exp(-2j * math.pi * 19 * index / 64)
                expected -= .5 * exp(-2j * math.pi * 41 * index / 64)
                self.assertEqual(point.frequency_hz, index * RATE / 64)
                self.assertLess(abs(complex(*point.transfer) - expected), 1e-12)
        self.assertEqual(result.bins[0].transfer, (F(-1, 4), 0))
        self.assertEqual(result.bins[16].transfer, (0, F(3, 4)))
        self.assertEqual(result.bins[32].transfer, (F(1, 4), 0))

    def test_rejects_undersized_grid_and_missing_tail(self):
        with self.assertRaisesRegex(ValueError, "transform is shorter"):
            measure(STIMULUS, OBSERVATION, replace(LINEAR_PROFILE, transform_length=32))
        self.assertEqual(OBSERVATION[-1], -1/32)
        with self.assertRaisesRegex(ValueError, "complete linear interval"):
            measure(STIMULUS, OBSERVATION[:-1], LINEAR_PROFILE)
        with self.assertRaisesRegex(ValueError, "transform is shorter"):
            measure(STIMULUS, OBSERVATION, replace(LINEAR_PROFILE, transform_length=44))
        exact_length = measure(STIMULUS, OBSERVATION, replace(LINEAR_PROFILE, transform_length=45))
        self.assertLess(max(map(abs, exact_length.residual)), 1e-12)

    def test_only_the_declared_interval_enters_the_model(self):
        guarded = (.125, -.25) + OBSERVATION + (.375, .0625)
        profile = replace(LINEAR_PROFILE, pre_guard_frames=2, post_guard_frames=2)
        result = measure(STIMULUS, guarded, profile, response_start=ORIGIN - 2)
        clean = measure(STIMULUS, OBSERVATION, LINEAR_PROFILE)
        self.assertEqual(result.capture.planes[0], guarded)
        self.assertEqual(result.capture.start_sample, ORIGIN - 2)
        self.assertEqual(result.capture.end_sample_exclusive, ORIGIN + 47)
        self.assertEqual(result.analyzed_response_interval, (ORIGIN, ORIGIN + 45))
        self.assertEqual(result.taps, clean.taps)
        self.assertEqual(result.residual, clean.residual)
        with self.assertRaisesRegex(ValueError, "requested guards"):
            measure(STIMULUS, guarded[:-1], profile, response_start=ORIGIN - 2)
        with self.assertRaisesRegex(ValueError, "requested guards"):
            measure(STIMULUS, guarded[1:], profile, response_start=ORIGIN - 1)

    def test_offset_changes_reported_delay_only(self):
        capture = (0,) * 7 + OBSERVATION
        raw = replace(LINEAR_PROFILE, response_frames=49)
        correction = TimingCorrection(7, "measured sample-clock offset")
        result = measure(STIMULUS, capture, replace(raw, correction=correction))
        self.assertEqual(result.taps, measure(STIMULUS, capture, raw).taps)
        self.assertEqual(result.first_arrival.observed_sample, ORIGIN + 26)
        self.assertEqual(result.strongest_peak.observed_sample, ORIGIN + 48)
        self.assertEqual(result.first_arrival.observed_delay_samples, 26)
        self.assertEqual(result.strongest_peak.observed_delay_samples, 48)
        self.assertEqual(result.first_arrival.corrected_delay_seconds, F(19, 48_000))
        self.assertEqual(result.strongest_peak.corrected_delay_samples, 41)
        self.assertIs(result.profile.correction, correction)

    def test_negative_offset_and_rational_rate_keep_exact_delays(self):
        exact_rate = F(48_000_000, 1001)
        source_epoch = replace(REFERENCE, rate_hz=exact_rate)
        response_epoch = replace(MEASUREMENT, rate_hz=exact_rate)
        result = measure_impulse_response(
            CaptureWindow(source_epoch, ORIGIN, ((1,),)),
            CaptureWindow(response_epoch, ORIGIN, ((0, -.5),)),
            excitation_channel="drive", response_channel="mic",
            profile=ImpulseProfile(2, F(1, 8), correction=TimingCorrection(-2, "paired marker")),
        )
        self.assertEqual(result.first_arrival.observed_sample, ORIGIN + 1)
        self.assertEqual(result.first_arrival.corrected_delay_samples, 3)
        self.assertEqual(result.first_arrival.corrected_delay_seconds, F(3, 1) / exact_rate)

    def test_scope_acquisition_rejects_a_missing_block(self):
        scope = ScopeAcquisition(MEASUREMENT, window_frames=5, hop_frames=5, history_frames=5)
        start = MEASUREMENT.origin_sample
        self.assertEqual(scope.ingest(epoch=MEASUREMENT, start_sample=start, planes=((0, 0),)), ())
        with self.assertRaisesRegex(ValueError, "gap"):
            scope.ingest(epoch=MEASUREMENT, start_sample=start + 3, planes=((0, 0),))
        self.assertEqual(scope.next_sample, start + 2)
        capture, = scope.ingest(epoch=MEASUREMENT, start_sample=start + 2, planes=((0, -.5, .25),))
        result = measure_impulse_response(
            CaptureWindow(REFERENCE, start, ((1,),)), capture,
            excitation_channel="drive", response_channel="mic", profile=ImpulseProfile(5, .125),
        )
        self.assertEqual(result.first_arrival.observed_delay_samples, 3)
        self.assertEqual(result.residual, (0,) * 5)


class ExcitationTests(unittest.TestCase):
    def test_null_mask_crop_and_linear_residual(self):
        profile = ImpulseProfile(2, .1, transform_length=16)
        result = measure((1, -1), (.5, -.25, -.25), profile)
        self.assertEqual(result.bins[0].status, "unexcited")
        self.assertIsNone(result.bins[0].transfer)
        self.assertEqual(result.bins[0].excitation_power, 0)
        self.assertEqual(result.valid_bin_mask, (False,) + (True,) * 8)
        ideal_grid = (F(29, 64), F(13, 64)) + (F(-3, 64),) * 14
        self.assertLess(max(abs(got - want) for got, want in zip(result.inverse_grid, ideal_grid)), 1e-12)
        ideal_residual = (F(3, 64), 0, F(-3, 64))
        self.assertLess(max(abs(got - want) for got, want in zip(result.residual, ideal_residual)), 1e-12)
        self.assertEqual(result.taps, result.inverse_grid[:2])

    def test_regularization_changes_gain_but_preserves_null_status(self):
        profile = ImpulseProfile(2, .1, transform_length=16, regularization=F(1, 1000))
        result = measure((1, -1), (.5, -.25, -.25), profile)
        self.assertEqual(result.bins[0].status, "unexcited")
        self.assertEqual(result.bins[8].transfer, (F(1000, 4001), 0))

    def test_floor_equality_and_scaling_the_regularization(self):
        profile = ImpulseProfile(1, .1, transform_length=1, excitation_power_floor=4, regularization=4)
        result = measure((2,), (-1,), profile)
        self.assertEqual(result.bins[0].excitation_power, 4)
        self.assertEqual(result.bins[0].transfer, (F(-1, 4), 0))
        self.assertEqual(result.taps, (F(-1, 4),))
        self.assertEqual(result.residual, (F(-1, 2),))
        scaled = measure((8,), (-4,), replace(profile, excitation_power_floor=64, regularization=64))
        self.assertEqual(scaled.taps, result.taps)
        unavailable = measure((2,), (-1,), replace(profile, excitation_power_floor=F(4097, 1024)))
        self.assertEqual(unavailable.bins[0].status, "below_floor")
        self.assertIsNone(unavailable.taps)
        self.assertIsNone(unavailable.inverse_grid)
        self.assertIsNone(unavailable.residual)

    def test_non_axis_cancellation_is_unavailable_at_zero_requested_floor(self):
        result = measure((1, 1, 1), (.5, .5, .5), ImpulseProfile(1, .125, transform_length=6))
        self.assertNotEqual(result.bins[2].status, "qualified")
        self.assertIsNone(result.bins[2].transfer)
        self.assertFalse(result.valid_bin_mask[2])
        self.assertEqual(result.bins[0].transfer, (F(1, 2), 0))

    def test_tiny_nonzero_dc_survives_exact_axis_cancellation(self):
        tiny = math.ulp(0.0)
        signal = (1.0, tiny, -1.0)
        result = measure(signal, signal, ImpulseProfile(1, .125, transform_length=4))
        self.assertEqual(result.bins[0].excitation_power, F(tiny)**2)
        self.assertEqual(result.bins[0].transfer, (1, 0))
        self.assertEqual(result.taps, (1,))
        self.assertEqual(result.residual, (0,) * 3)

    def test_zero_output_differs_from_unexcited_input(self):
        profile = ImpulseProfile(1, .125, transform_length=2)
        result = measure((1, 1), (0, 0), profile)
        self.assertEqual(tuple(p.status for p in result.bins), ("qualified", "unexcited"))
        self.assertEqual(result.bins[0].transfer, (0, 0))
        self.assertEqual(result.taps, (0,))
        self.assertEqual(result.residual, (0, 0))
        self.assertIsNone(result.strongest_peak)
        silent_input = measure((0, 0), (1, 0), profile)
        self.assertEqual(silent_input.valid_bin_mask, (False, False))
        self.assertIsNone(silent_input.taps)
        self.assertIsNone(silent_input.first_arrival)

    def test_inverse_keeps_odd_partner_and_even_nyquist_weights(self):
        taps = (0, .25, -.5)
        for size in (3, 4, 5):
            with self.subTest(size=size):
                result = measure((1,), taps, ImpulseProfile(3, .125, transform_length=size))
                self.assertLess(max(abs(got - want) for got, want in zip(result.taps, taps)), 1e-12)
                self.assertLess(max(map(abs, result.residual)), 1e-12)
                self.assertEqual(len(result.bins), size // 2 + 1)

    def test_extreme_represented_samples_use_exact_ratios(self):
        smallest = math.ulp(0.0)
        largest = sys.float_info.max
        for x, y in ((smallest, largest), (largest, smallest)):
            for size in (None, 1):
                with self.subTest(x=x, size=size):
                    expected = F(y) / F(x)
                    result = measure((x,), (y,), ImpulseProfile(1, expected / 2, transform_length=size))
                    self.assertEqual(result.taps, (expected,))
                    self.assertEqual(result.residual, (0,))
                    self.assertEqual(result.first_arrival.signed_amplitude, expected)


class PathAndArrivalTests(unittest.TestCase):
    def test_direct_gain_and_threshold_on_signed_taps(self):
        result = measure((-2,), (0, .5, -1), ImpulseProfile(3, F(1, 4)))
        self.assertEqual(result.taps, (0, F(-1, 4), F(1, 2)))
        self.assertEqual(result.first_arrival.observed_delay_samples, 1)
        self.assertEqual(result.first_arrival.signed_amplitude, F(-1, 4))
        self.assertEqual(result.strongest_peak.observed_delay_samples, 2)
        self.assertEqual(result.residual, (0, 0, 0))
        self.assertEqual(result.valid_bin_mask, ())

    def test_search_interval_and_peak_tie(self):
        profile = ImpulseProfile(4, F(1, 2), arrival_interval=(1, 3))
        result = measure((1,), (1, -.5, .5, 1), profile)
        self.assertEqual(result.first_arrival.observed_delay_samples, 1)
        self.assertEqual(result.strongest_peak.signed_amplitude, F(-1, 2))
        self.assertEqual(result.strongest_peak.observed_delay_samples, 1)
        raised = measure((1,), (1, -.5, .5, 1), replace(profile, arrival_threshold=F(3, 4)))
        self.assertIsNone(raised.first_arrival)
        self.assertEqual(raised.strongest_peak.observed_delay_samples, 1)

    def test_direct_zero_input_withholds_estimate(self):
        result = measure((0,), (1,), ImpulseProfile(1, .125))
        self.assertIsNone(result.taps)
        self.assertIsNone(result.residual)
        self.assertIsNone(result.strongest_peak)
        with self.assertRaisesRegex(ValueError, "single-sample"):
            measure((1, 1), (1, 1), ImpulseProfile(1, .125))

    def test_selected_channels_and_original_tap_units(self):
        reference = replace(REFERENCE, channel_ids=("other", "drive"))
        measurement = replace(MEASUREMENT, channel_ids=("mic", "other"))
        first = CaptureWindow(reference, ORIGIN, ((16,), (2,)))
        second = CaptureWindow(measurement, ORIGIN, ((.5, -.25), (4, 4)))
        profile = ImpulseProfile(2, .125)
        result = measure_impulse_response(first, second, excitation_channel="drive", response_channel="mic",
                                          profile=profile)
        self.assertEqual(result.taps, (F(1, 4), F(-1, 8)))
        self.assertEqual((result.excitation.epoch.units, result.capture.epoch.units), ("V", "Pa"))
        self.assertIs(result.capture, second)
        with self.assertRaisesRegex(ValueError, "name a plane"):
            measure_impulse_response(first, second, excitation_channel="missing", response_channel="mic",
                                     profile=profile)

    def test_mismatched_clock_rate_epoch_and_origin_reject(self):
        for change in ({"clock_domain": "other"}, {"epoch_id": "restart"},
                       {"origin_sample": ORIGIN - 9}, {"rate_hz": F(44_100)}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "same sample clock"):
                measure((1,), (1,), ImpulseProfile(1, .125), output_epoch=replace(MEASUREMENT, **change))

    def test_invalid_numeric_values_configuration_and_evidence(self):
        for keyword, value in (
            ("response_frames", True), ("arrival_threshold", 0), ("arrival_threshold", math.nan),
            ("arrival_threshold", True), ("transform_length", 257), ("regularization", -1),
            ("regularization", math.inf), ("excitation_power_floor", -1),
            ("arrival_interval", (0, 2)), ("arrival_interval", (0, 0)), ("pre_guard_frames", -1),
        ):
            fields = {"response_frames": 1, "arrival_threshold": .125, "transform_length": 1}
            fields[keyword] = value
            with self.subTest(keyword=keyword, value=value), self.assertRaises(ValueError):
                ImpulseProfile(**fields)
        with self.assertRaisesRegex(ValueError, "require a transform"):
            ImpulseProfile(1, .125, regularization=1)
        with self.assertRaisesRegex(ValueError, "acquisition evidence"):
            TimingCorrection(1, " ")
        with self.assertRaisesRegex(ValueError, "finite"):
            measure((1,), (math.nan,), ImpulseProfile(1, .125))


if __name__ == "__main__":
    unittest.main()
