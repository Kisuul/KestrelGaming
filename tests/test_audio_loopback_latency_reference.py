"""Independent loopback timing, support, arrival, and counter fixtures."""

from dataclasses import replace
from fractions import Fraction as F
from math import ulp
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in ("audio-loopback-latency", "audio-cross-correlation", "audio-stereo-correlation",
              "audio-oscilloscope", "audio-timebase-sync"):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_loopback_latency import (
    ArrivalRule, CounterEpoch, CounterPair, LoopbackPath, fit_counter_trend, measure_loopback,
)
from reference_oscilloscope import CaptureWindow, ScopeEpoch
from reference_timebase import SampleRate


ORIGIN = 2**60 + 37
RATE = F(48_000)
SEND = ScopeEpoch("trial", ORIGIN, RATE, "duplex clock", "send tap", "PCM", ("probe",))
RETURN = replace(SEND, tap_id="return tap", channel_ids=("received",))
PATH = LoopbackPath("desktop loopback", "electrical", "send tap", "probe", "return tap", "received")
RULE = ArrivalRule(1, F(3, 4))
PROBE = (1, -1, 1, 1, -1, -1, -1, 1)
BOUNDS = (1160, 1340)


def long_case(early=.25, late=.8, *, crop=(1000, 1400), returned_epoch=RETURN):
    reference = (0,) * 40 + PROBE + (0,) * 80
    response = [0.] * 1500
    response[1107:1115] = [early * value for value in PROBE]
    response[1240:1248] = [late * value for value in PROBE]
    start, end = crop
    return (CaptureWindow(SEND, ORIGIN, (reference,)),
            CaptureWindow(returned_epoch, ORIGIN + 120 + start, (response[start:end],)))


def measure_long(early=.25, late=.8, *, crop=(1000, 1400), rule=RULE, **kwargs):
    return measure_loopback(*long_case(early, late, crop=crop, **kwargs), path=PATH,
                            send_marker_sample=ORIGIN + 40, delay_bounds=BOUNDS, rule=rule)


def measure_short(reference, response, bounds, *, rule=RULE, reference_start=ORIGIN, return_start=ORIGIN):
    return measure_loopback(CaptureWindow(SEND, reference_start, (reference,)),
                            CaptureWindow(RETURN, return_start, (response,)),
                            path=PATH, send_marker_sample=reference_start,
                            delay_bounds=bounds, rule=rule)


class ArrivalTests(unittest.TestCase):
    def test_first_and_strongest_retain_exact_clock_coordinates(self):
        result = measure_long()
        self.assertEqual(result.status, "measured")
        self.assertEqual(result.send_marker_sample, ORIGIN + 40)
        self.assertEqual(result.supported_delay_bounds, BOUNDS)
        self.assertEqual(result.correlation.evaluated_delay_bounds, BOUNDS)
        self.assertEqual(len(result.correlation.curve), 181)
        self.assertTrue(all(row.pair_count == 128 for row in result.correlation.curve))
        self.assertEqual(tuple(group.delay_bounds for group in result.peaks), ((1187, 1187), (1320, 1320)))
        self.assertEqual(result.first, result.peaks[0])
        self.assertEqual(result.strongest, result.peaks[1:])
        for peak, local_lag, delay, received, score in (
            (result.first, 67, 1187, ORIGIN + 1227, 2),
            (result.strongest[0], 200, 1320, ORIGIN + 1360, 8 * F(.8)),
        ):
            point, = peak.matches
            self.assertEqual(point.observation.delay_seconds, F(delay, 48_000))
            self.assertEqual((point.observation.local_lag, point.return_marker_sample), (local_lag, received))
            self.assertEqual((point.observation.raw_sum, point.squared_cosine), (score, 1))
            self.assertEqual(point.observation.measurement_interval, (ORIGIN + delay, ORIGIN + delay + 128))
            self.assertFalse(peak.on_search_edge)
            self.assertFalse(peak.on_support_edge)

    def test_crop_changes_local_lags_without_changing_clock_delays(self):
        result = measure_long(crop=(1010, 1380))
        arrivals = tuple(group.matches[0] for group in result.peaks)
        self.assertEqual(tuple(x.observation.local_lag for x in arrivals), (57, 190))
        self.assertEqual(tuple(x.observation.delay_samples for x in arrivals), (1187, 1320))
        self.assertEqual(tuple(x.return_marker_sample for x in arrivals), (ORIGIN + 1227, ORIGIN + 1360))

    def test_inversion_and_equal_strongest_peaks(self):
        positive = measure_long(early=-.25)
        self.assertEqual(positive.first.delay_bounds, (1320, 1320))
        absolute = measure_long(early=-.25, rule=replace(RULE, peak_rule="absolute"))
        self.assertEqual(absolute.first.delay_bounds, (1187, 1187))
        self.assertEqual(absolute.first.matches[0].observation.raw_sum, -2)
        self.assertEqual(absolute.first.strength, 2)
        self.assertEqual(tuple(peak.delay_bounds for peak in absolute.strongest), ((1320, 1320),))
        tied = measure_long(late=.25)
        self.assertEqual(tuple(peak.delay_bounds for peak in tied.strongest), ((1187, 1187), (1320, 1320)))

    def test_local_maxima_retain_flat_peaks_and_flag_inclusive_edges(self):
        profile = ArrivalRule(1, F(1, 2), "absolute")
        response = (0, 1, 1, 1, 0, -1, -1, 0, 0)
        result = measure_short((1, 1), response, (0, 7), rule=profile)
        self.assertEqual(tuple(peak.delay_bounds for peak in result.peaks), ((1, 2), (5, 5)))
        self.assertEqual(result.strongest, result.peaks)
        self.assertEqual(tuple(item.observation.raw_sum for item in result.first.matches), (2, 2))
        self.assertFalse(result.first.on_search_edge)
        cropped = measure_short((1, 1), response, (2, 5), rule=profile)
        self.assertEqual(tuple(peak.delay_bounds for peak in cropped.peaks), ((2, 2), (5, 5)))
        self.assertTrue(all(peak.on_search_edge and peak.on_support_edge for peak in cropped.peaks))

    def test_shape_gate_rejects_louder_mismatched_impulse(self):
        response = [0] * 24
        response[2] = 10
        response[12:16] = [.5, -.5, .5, -.5]
        result = measure_short((1, -1, 1, -1), response, (0, 20))
        self.assertGreater(result.correlation.peaks[0].raw_sum, result.strongest[0].strength)
        self.assertEqual(tuple(peak.delay_bounds for peak in result.peaks), ((12, 12),))

    def test_gate_equality_and_power_thresholds(self):
        reference = (1, -1, 1, -1)
        response = (.5, -.5, .5, -.5)
        rule = ArrivalRule(2, 1, reference_power_floor=1, return_power_floor=F(1, 4))
        measured = measure_short(reference, response, (0, 0), rule=rule)
        self.assertEqual(measured.first.strength, 2)
        self.assertEqual(measured.first.matches[0].squared_cosine, 1)
        for edit in ({"minimum_product": 2 + F(1, 2**60)}, {"return_power_floor": F(1, 3)},
                     {"reference_power_floor": 2}):
            with self.subTest(edit=edit):
                rejected = measure_short(reference, response, (0, 0), rule=replace(rule, **edit))
                self.assertEqual(rejected.status, "no_qualified_arrival")

    def test_fixed_support_retains_subnormal_and_large_probes(self):
        for sample in (ulp(0.0), sys.float_info.max):
            with self.subTest(sample=sample):
                result = measure_short((sample, -sample), (sample, -sample), (0, 0), rule=ArrivalRule(0, 1))
                self.assertEqual(result.first.strength, 2 * F(sample)**2)
                self.assertEqual(result.first.matches[0].squared_cosine, 1)

    def test_signed_delay_and_valid_zero(self):
        reference = (1, -1, 1)
        zero = measure_short(reference, reference, (0, 0), rule=ArrivalRule(1, 1))
        self.assertEqual(zero.first.delay_bounds, (0, 0))
        self.assertEqual(zero.first.matches[0].return_marker_sample, ORIGIN)
        negative = measure_short(reference, reference, (-1, -1), rule=ArrivalRule(1, 1),
                                 reference_start=ORIGIN + 1)
        self.assertEqual(negative.first.matches[0].observation.delay_seconds, -F(1, 48_000))
        self.assertEqual(negative.first.matches[0].return_marker_sample, ORIGIN)


class SupportTests(unittest.TestCase):
    def test_partial_overlap_never_selects_full_range_result(self):
        for crop, support, diagnostic in (
            ((1080, 1400), (1200, 1340), (1320, 1320)),
            ((1000, 1280), (1160, 1272), (1187, 1187)),
        ):
            with self.subTest(crop=crop):
                result = measure_long(crop=crop)
                self.assertEqual(result.correlation.evaluated_delay_bounds, BOUNDS)
                self.assertEqual(result.supported_delay_bounds, support)
                self.assertEqual(result.status, "incomplete_support")
                self.assertEqual(tuple(peak.delay_bounds for peak in result.peaks), (diagnostic,))
                self.assertIsNone(result.first)
                self.assertEqual(result.strongest, ())

    def test_supported_edge_and_missing_full_support(self):
        result = measure_short((1, -1), (1, -1), (-1, 1), rule=ArrivalRule(1, 1))
        self.assertEqual(result.supported_delay_bounds, (0, 0))
        self.assertEqual(result.status, "incomplete_support")
        self.assertEqual(len(result.peaks), 1)
        self.assertFalse(result.peaks[0].on_search_edge)
        self.assertTrue(result.peaks[0].on_support_edge)
        too_short = measure_short((1, -1, 1), (1, -1), (-1, 1))
        self.assertIsNone(too_short.supported_delay_bounds)
        self.assertEqual(too_short.peaks, ())
        disjoint = measure_short((1, -1), (1, -1), (10, 12))
        self.assertIsNone(disjoint.correlation.evaluated_delay_bounds)
        self.assertEqual(disjoint.status, "incomplete_support")

    def test_complete_silent_search_has_no_qualified_arrival(self):
        result = measure_long(early=0, late=0)
        self.assertEqual(result.supported_delay_bounds, BOUNDS)
        self.assertEqual(result.status, "no_qualified_arrival")
        self.assertIsNone(result.first)
        self.assertEqual(result.peaks, ())

    def test_wrong_clock_epoch_rate_and_tap_are_rejected(self):
        for changes in ({"clock_domain": "other clock"}, {"epoch_id": "reset"}, {"rate_hz": F(44_100)},
                        {"origin_sample": ORIGIN - 1}):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, "must share"):
                measure_long(returned_epoch=replace(RETURN, **changes))
        with self.assertRaisesRegex(ValueError, "capture taps"):
            measure_long(returned_epoch=replace(RETURN, tap_id="wrong tap"))

    def test_marker_and_rules_validate(self):
        for mark in (ORIGIN - 1, ORIGIN + 128, True):
            with self.subTest(mark=mark), self.assertRaisesRegex(ValueError, "send marker"):
                measure_loopback(*long_case(), path=PATH, send_marker_sample=mark, delay_bounds=BOUNDS, rule=RULE)
        for changes in ({"minimum_squared_cosine": 2}, {"minimum_product": float("inf")},
                        {"return_power_floor": -1}, {"peak_rule": "either"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(RULE, **changes)


SEND_COUNTER = CounterEpoch("output counter", "clock run", SampleRate(48_000))
RETURN_COUNTER = CounterEpoch("input counter", "clock run", SampleRate(48_000))
SENDS = (0, 240_000, 480_000)
RETURNS = (720, 240_732, 480_744)


def counter_pairs(send=SENDS, returned=RETURNS, send_epoch=SEND_COUNTER, return_epoch=RETURN_COUNTER):
    return tuple(CounterPair(send_epoch, return_epoch, x, y) for x, y in zip(send, returned))


class CounterFitTests(unittest.TestCase):
    def test_fifty_ppm_and_middle_counter_step(self):
        fitted = fit_counter_trend(counter_pairs())
        self.assertEqual(fitted.slope, F(20001, 20000))
        self.assertEqual(fitted.intercept_input_frames, 720)
        self.assertEqual(fitted.relative_slope_ppm, 50)
        self.assertEqual(fitted.residual_input_frames, (0, 0, 0))
        changed = fit_counter_trend(counter_pairs(returned=(720, 240_735, 480_744)))
        self.assertEqual(changed.slope, fitted.slope)
        self.assertEqual(changed.intercept_input_frames, 721)
        self.assertEqual(changed.residual_input_frames, (-1, 2, -1))

    def test_large_counter_origins_preserve_slope_and_residuals(self):
        send_offset, return_offset = 2**60 + 13, 2**62 + 29
        data = counter_pairs(tuple(x + send_offset for x in SENDS), tuple(y + return_offset for y in RETURNS))
        fitted = fit_counter_trend(data)
        self.assertEqual(fitted.residual_input_frames, (0, 0, 0))
        self.assertEqual(fitted.relative_slope_ppm, 50)
        self.assertEqual(fitted.intercept_input_frames, 720 + return_offset - F(20001, 20000) * send_offset)

    def test_relative_ratio_uses_both_nominal_rates(self):
        source = replace(SEND_COUNTER, nominal_rate=SampleRate(44_100))
        pairs = counter_pairs((0, 44_100, 88_200), (720, 48_720, 96_720), send_epoch=source)
        fitted = fit_counter_trend(pairs)
        self.assertEqual(fitted.nominal_rate_ratio, F(160, 147))
        self.assertEqual(fitted.slope, F(160, 147))
        self.assertEqual(fitted.relative_slope_ppm, 0)
        equivalent = replace(source, nominal_rate=SampleRate(88_200, 2))
        self.assertEqual(fit_counter_trend((pairs[0], replace(pairs[1], send=equivalent))).slope, F(160, 147))

    def test_resets_rate_changes_and_backward_counters_cannot_share_fit(self):
        first, second, last = counter_pairs()
        for epoch in (replace(RETURN_COUNTER, epoch_id="after reset"),
                      replace(RETURN_COUNTER, clock_domain="another clock"),
                      replace(RETURN_COUNTER, nominal_rate=SampleRate(44_100))):
            with self.subTest(epoch=epoch), self.assertRaisesRegex(ValueError, "one clock"):
                fit_counter_trend((first, second, replace(last, returned=epoch)))
        for changed in (replace(last, return_sample=100), replace(last, send_sample=second.send_sample)):
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError, "advance strictly"):
                fit_counter_trend((first, second, changed))
        with self.assertRaisesRegex(ValueError, "two to 1024"):
            fit_counter_trend((first,))


if __name__ == "__main__":
    unittest.main()
