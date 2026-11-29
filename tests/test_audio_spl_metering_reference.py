"""Calibrated pressure, sound-level quantities, sample coverage, and weighting."""

from dataclasses import replace
from fractions import Fraction as F
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in (
    "audio-spl-metering", "audio-dropout-detection", "audio-envelope-dynamics",
    "audio-filter-design", "audio-oscilloscope", "audio-rms-crest-factor", "audio-timebase-sync",
):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_dropout_detection import FrameInterval
from reference_filter_design import Biquad, SOSDesign, frequency_response
from reference_oscilloscope import MAX_BLOCK_FRAMES, MAX_SAMPLE_INDEX, ScopeEpoch
from reference_spl_metering import (
    AIR_REFERENCE_PA, SPLStream, WeightingProfile, Z_WEIGHTING,
    analog_weighting_db, bilinear_weighting, calibration_gain, summarize_spl,
)
from reference_timebase import DiscontinuityError


ORIGIN = 2**60 + 52
FS = 48000
CALIBRATION = "test microphone and fixed input gain"
EPOCH = ScopeEpoch("capture", ORIGIN, F(FS), "capture-clock", "calibrated microphone", "Pa", ("M",))


def stream(epoch=EPOCH, *, weighting=Z_WEIGHTING, calibration=CALIBRATION):
    return SPLStream(epoch, calibration_id=calibration, weighting=weighting)


def feed(meter, samples, *, epoch=EPOCH, start=None, overload=False):
    return meter.ingest(epoch=epoch, start_sample=meter.next_sample if start is None else start,
                        pressure_planes=(samples,), overload=overload)


def summarize(blocks, start, stop, *, epoch=EPOCH, weighting=Z_WEIGHTING, channel="M", calibration=CALIBRATION):
    return summarize_spl(blocks, epoch=epoch, calibration_id=calibration, weighting=weighting,
                         channel_id=channel, requested=FrameInterval(start, stop))


def synthetic_sos(section, rate=F(FS)):
    return WeightingProfile("A", "synthetic filter fixture", SOSDesign(rate, (section,), "test cascade"))


class PressureTests(unittest.TestCase):
    def test_pascal_reference_and_exact_94_db_gain_are_distinct(self):
        self.assertEqual(AIR_REFERENCE_PA, F(1, 50000))
        base = feed(stream(), (1., -1.))
        pressure = summarize((base,), ORIGIN, ORIGIN + 2)
        self.assertAlmostEqual(pressure.interval_leq_db, 93.97940008672037, places=12)
        self.assertEqual(pressure.observed_mean_square_pa2, 1)

        gain = calibration_gain(94.0, .125)
        self.assertAlmostEqual(gain, 8.018995738036356, places=13)
        self.assertAlmostEqual(gain * .125, 1.0023744672545445, places=14)
        half = feed(stream(), (gain / 16, -gain / 16))
        self.assertAlmostEqual(summarize((half,), ORIGIN, ORIGIN + 2).interval_leq_db,
                               87.97940008672037, places=12)

    def test_invalid_calibration_inputs_are_unavailable(self):
        for level, rms in ((math.inf, .5), (True, .5), (94, 0), (94, -1), (94, math.nan),
                           (94, True), (1e308, 1), (-1e308, 1), (94, 2**2048)):
            with self.subTest(level=level, rms=rms), self.assertRaises(ValueError):
                calibration_gain(level, rms)

    def test_one_pascal_peak_sine_has_lower_equivalent_level(self):
        signal = tuple(math.sin(math.tau * (n % 48) / 48) for n in range(240))
        value = feed(stream(), signal)
        report = summarize((value,), ORIGIN, ORIGIN + len(signal))
        self.assertAlmostEqual(report.interval_leq_db, 90.96910013008056, places=12)
        self.assertAlmostEqual(report.observed_sample_peak.sample_peak_db, 93.97940008672037, places=12)
        self.assertEqual(report.observed_sample_peak.sample, ORIGIN + 12)

    def test_digital_units_and_missing_calibration_reject(self):
        with self.assertRaisesRegex(ValueError, "pressure epoch in Pa"):
            stream(replace(EPOCH, units="FS"))
        for invalid in ("", " ", None):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "calibration"):
                stream(calibration=invalid)

    def test_equivalent_power_retains_extreme_finite_pressure_squares(self):
        for value in (1e308, math.ulp(0.0)):
            with self.subTest(value=value):
                block = feed(stream(), (value,))
                result = summarize((block,), ORIGIN, ORIGIN + 1)
                self.assertEqual(result.observed_mean_square_pa2, F(value)**2)
                self.assertTrue(math.isfinite(result.interval_leq_db))


class TimeWeightingTests(unittest.TestCase):
    def test_fast_and_slow_step_and_decay_match_the_closed_form(self):
        one_time_constant = 1 - math.exp(-1)
        decay = one_time_constant * math.exp(-1)
        for length, mode in ((6000, "fast"), (48000, "slow")):
            with self.subTest(mode=mode):
                meter = stream()
                blocks = []
                for pressure in (1., 0.):
                    for i in range(0, length, 213):
                        samples = (-pressure, pressure) * 107
                        blocks.append(feed(meter, samples[:min(213, length - i)]))
                    final = blocks[-1].channels[0]
                    end = getattr(final, f"{mode}_end")
                    expect = one_time_constant if pressure else decay
                    self.assertAlmostEqual(float(end.mean_square_pa2), expect, places=11)
                    target_db = 10 * math.log10(expect / float(AIR_REFERENCE_PA**2))
                    self.assertAlmostEqual(end.level_db, target_db, places=10)
                report = summarize(blocks, ORIGIN, ORIGIN + 2*length)
                maximum = getattr(report, f"{mode}_max")
                self.assertEqual(maximum.ready_sample_exclusive, ORIGIN + length)
                self.assertEqual(report.observed_mean_square_pa2, F(1, 2))
                self.assertAlmostEqual(report.interval_leq_db, 90.96910013008056, places=12)

    def test_mid_block_maximum_precedes_the_end_state(self):
        pressure = (0., 0., 2., 0., 0., 0., 0., 0.)
        whole = feed(stream(), pressure)
        channel = whole.channels[0]
        self.assertEqual(channel.fast_max.ready_sample_exclusive, ORIGIN + 3)
        self.assertEqual(channel.slow_max.ready_sample_exclusive, ORIGIN + 3)
        self.assertEqual(channel.sample_peak.sample, ORIGIN + 2)
        self.assertEqual(channel.sample_peak.pressure_pa, 2.)
        self.assertAlmostEqual(float(channel.fast_max.mean_square_pa2), 0.0006666111141974023, places=15)
        self.assertAlmostEqual(float(channel.fast_end.mean_square_pa2), 0.0006660558363334824, places=15)
        self.assertLess(channel.slow_max.rms_pa, channel.fast_max.rms_pa)
        meter = stream()
        blocks = tuple(feed(meter, part) for part in (pressure[:3], pressure[3:5], pressure[5:]))
        self.assertEqual(summarize(blocks, ORIGIN, ORIGIN + 8), summarize((whole,), ORIGIN, ORIGIN + 8))
        self.assertEqual(blocks[-1].channels[0].fast_end, channel.fast_end)

    def test_warmup_state_contributes_to_time_weighting_only(self):
        meter = stream()
        feed(meter, (1., -1., 1., -1.))
        measured = feed(meter, (0., 0., 0., 0.))
        report = summarize((measured,), ORIGIN + 4, ORIGIN + 8)
        self.assertEqual(report.interval_leq_db, -math.inf)
        self.assertGreater(report.fast_max.rms_pa, 0)
        self.assertEqual(report.fast_max.ready_sample_exclusive, ORIGIN + 5)
        self.assertEqual(report.observed_sample_peak.pressure_pa, 0.)

    def test_pressure_channels_keep_independent_energy_and_history(self):
        epoch = replace(EPOCH, channel_ids=("L", "R"))
        meter = stream(epoch)
        blocks = (
            meter.ingest(epoch=epoch, start_sample=ORIGIN,
                         pressure_planes=((1., -1., 1.), (0., 0., 0.))),
            meter.ingest(epoch=epoch, start_sample=ORIGIN + 3,
                         pressure_planes=((0., 0., 0.), (2., -2., 2.))),
        )
        left = summarize(blocks, ORIGIN, ORIGIN + 6, epoch=epoch, channel="L")
        right = summarize(blocks, ORIGIN, ORIGIN + 6, epoch=epoch, channel="R")
        self.assertEqual((left.observed_mean_square_pa2, right.observed_mean_square_pa2), (F(1, 2), F(2)))
        self.assertEqual((left.fast_max.ready_sample_exclusive, right.fast_max.ready_sample_exclusive),
                         (ORIGIN + 3, ORIGIN + 6))
        self.assertEqual((left.observed_sample_peak.sample, right.observed_sample_peak.sample), (ORIGIN, ORIGIN + 3))
        self.assertEqual((left.observed_sample_peak.pressure_pa, right.observed_sample_peak.pressure_pa), (1., 2.))

    def test_declared_gap_resets_fast_and_slow_history(self):
        meter = stream()
        block = feed(meter, (1., -1.))
        with self.assertRaises(DiscontinuityError) as error:
            feed(meter, (0., 0.), start=ORIGIN + 5)
        self.assertEqual((error.exception.kind, error.exception.delta_samples), ("gap", 3))
        self.assertEqual(meter.next_sample, ORIGIN + 2)
        self.assertGreater(block.channels[0].fast_end.rms_pa, 0.)
        new = replace(EPOCH, epoch_id="resumed", origin_sample=ORIGIN + 5)
        meter.reset_epoch(new)
        after = feed(meter, (0., 0.), epoch=new)
        self.assertEqual(after.channels[0].fast_end.rms_pa, 0.)
        self.assertEqual(after.channels[0].slow_end.rms_pa, 0.)
        self.assertEqual(after.channels[0].fast_max.ready_sample_exclusive, ORIGIN + 6)
        with self.assertRaises(ValueError):
            meter.reset_epoch(EPOCH)
        self.assertEqual(meter.next_sample, ORIGIN + 7)

    def test_rational_clock_uses_exact_duration_and_correct_time_constant(self):
        rate = F(48000000, 1001)
        epoch = replace(EPOCH, rate_hz=rate)
        block = feed(stream(epoch), (1., -1., 1.), epoch=epoch)
        report = summarize((block,), ORIGIN, ORIGIN + 3, epoch=epoch)
        self.assertEqual(report.requested_seconds, 3 / rate)
        self.assertEqual(report.observed_exposure_pa2_seconds, 3 / rate)
        self.assertEqual(report.observed_mean_square_pa2, 1)
        expected = -math.expm1(-float(F(24) / rate))
        self.assertAlmostEqual(float(report.fast_max.mean_square_pa2), expected, places=15)

    def test_rejected_nonfinite_and_overloaded_blocks_leave_all_channels_intact(self):
        epoch = replace(EPOCH, channel_ids=("L", "R"))
        trial = stream(epoch)
        good = ((1., -1.), (.25, -.5))
        trial.ingest(epoch=epoch, start_sample=ORIGIN, pressure_planes=good)
        for bad in (((1., 1.), (0., math.nan)), ((1., 1.), (0.,)), ((1., 1.), (0., True))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                trial.ingest(epoch=epoch, start_sample=ORIGIN + 2, pressure_planes=bad)
            self.assertEqual(trial.next_sample, ORIGIN + 2)
        with self.assertRaisesRegex(ValueError, "overload"):
            trial.ingest(epoch=epoch, start_sample=ORIGIN + 2, pressure_planes=good, overload=True)
        fresh = stream(epoch)
        fresh.ingest(epoch=epoch, start_sample=ORIGIN, pressure_planes=good)
        self.assertEqual(trial.ingest(epoch=epoch, start_sample=ORIGIN + 2, pressure_planes=good),
                         fresh.ingest(epoch=epoch, start_sample=ORIGIN + 2, pressure_planes=good))

    def test_overlap_and_exclusive_limit_reject_atomically(self):
        origin = MAX_SAMPLE_INDEX - 2
        epoch = replace(EPOCH, origin_sample=origin)
        meter = stream(epoch)
        block = feed(meter, (.5,), epoch=epoch)
        with self.assertRaisesRegex(DiscontinuityError, "overlap"):
            feed(meter, (.5,), epoch=epoch, start=origin)
        self.assertEqual(block.interval.end_sample_exclusive, origin + 1)
        for bad in ((), (0.,) * (MAX_BLOCK_FRAMES + 1), (.5, .5)):
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                feed(meter, bad, epoch=epoch)
            self.assertEqual(meter.next_sample, origin + 1)
        final = feed(meter, (.5,), epoch=epoch)
        self.assertEqual(final.channels[0].fast_end.ready_sample_exclusive, MAX_SAMPLE_INDEX)


class CoverageTests(unittest.TestCase):
    def test_pooling_weights_energy_by_duration(self):
        for quiet_count, expected_power, expected_db in ((64, .0202, 77.03291378118661),
                                                         (192, .0103, 74.1077723337721)):
            with self.subTest(quiet_count=quiet_count):
                meter = stream()
                blocks = (feed(meter, (.020,) * quiet_count), feed(meter, (.200,) * 64))
                report = summarize(blocks, ORIGIN, ORIGIN + quiet_count + 64)
                self.assertAlmostEqual(float(report.observed_mean_square_pa2), expected_power, places=15)
                self.assertAlmostEqual(report.interval_leq_db, expected_db, places=12)
                self.assertEqual(report.requested_seconds, F(quiet_count + 64, FS))
                self.assertEqual(report.requested_seconds, report.observed_seconds)

    def test_missing_frames_leave_full_interval_unavailable(self):
        meter = stream()
        first = feed(meter, (1., -1.))
        new = replace(EPOCH, epoch_id="after gap", origin_sample=ORIGIN + 6)
        meter.reset_epoch(new)
        second = feed(meter, (1., -1.), epoch=new)
        report = summarize((first, second), ORIGIN, ORIGIN + 8)
        self.assertEqual(report.missing, (FrameInterval(ORIGIN + 2, ORIGIN + 6),))
        self.assertEqual((report.observed_frames, report.observed_seconds, report.requested_seconds),
                         (4, F(4, FS), F(8, FS)))
        self.assertAlmostEqual(report.observed_leq_db, 93.97940008672037, places=12)
        self.assertIsNone(report.interval_leq_db)
        self.assertIsNone(report.fast_max)
        self.assertIsNone(report.slow_max)
        self.assertEqual(report.observed_sample_peak.sample, ORIGIN)

    def test_prefix_suffix_missing_and_empty_observation(self):
        meter = stream()
        feed(meter, (0., 0.))
        middle = feed(meter, (1., 1.))
        report = summarize((middle,), ORIGIN, ORIGIN + 8)
        self.assertEqual(report.missing, (FrameInterval(ORIGIN, ORIGIN + 2), FrameInterval(ORIGIN + 4, ORIGIN + 8)))
        empty = summarize((), ORIGIN, ORIGIN + 8)
        self.assertEqual(empty.missing, (FrameInterval(ORIGIN, ORIGIN + 8),))
        self.assertEqual(empty.observed_seconds, 0)
        self.assertIsNone(empty.observed_mean_square_pa2)
        self.assertIsNone(empty.observed_leq_db)
        self.assertIsNone(empty.observed_sample_peak)

    def test_silence_has_observed_energy_and_a_negative_infinity_level(self):
        measured = feed(stream(), (0.,) * 4)
        report = summarize((measured,), ORIGIN, ORIGIN + 4)
        self.assertEqual(report.missing, ())
        self.assertEqual(report.observed_mean_square_pa2, 0)
        self.assertEqual(report.interval_leq_db, -math.inf)
        self.assertEqual(report.fast_max.level_db, -math.inf)
        self.assertEqual(report.observed_seconds, F(4, FS))

    def test_contiguous_reset_keeps_energy_with_distinct_temporal_history(self):
        meter = stream()
        first = feed(meter, (1., -1.))
        new = replace(EPOCH, epoch_id="restarted", origin_sample=ORIGIN + 2)
        meter.reset_epoch(new)
        second = feed(meter, (1., 1.), epoch=new)
        report = summarize((first, second), ORIGIN, ORIGIN + 4)
        self.assertEqual(report.missing, ())
        self.assertEqual(report.observed_mean_square_pa2, 1)
        self.assertIsNotNone(report.interval_leq_db)
        self.assertIsNone(report.fast_max)
        self.assertIsNone(report.slow_max)

    def test_bad_block_order_overlap_and_partial_block_fail(self):
        meter = stream()
        first, second = feed(meter, (1., 1.)), feed(meter, (1., 1.))
        for order in ((first, first), (second, first)):
            with self.subTest(order=order), self.assertRaisesRegex(ValueError, "ordered, disjoint"):
                summarize(order, ORIGIN, ORIGIN + 4)
        with self.assertRaisesRegex(ValueError, "inside"):
            summarize((first,), ORIGIN, ORIGIN + 1)

    def test_incompatible_pressure_context_fails_pooling(self):
        reference = feed(stream(), (1., 1.))
        variations = (
            replace(reference, calibration_id="different gain"),
            replace(reference, weighting=WeightingProfile("Z", "different profile")),
            replace(reference, epoch=replace(EPOCH, rate_hz=F(96000))),
            replace(reference, epoch=replace(EPOCH, clock_domain="another clock")),
            replace(reference, epoch=replace(EPOCH, units="FS")),
            replace(reference, epoch=replace(EPOCH, tap_id="another microphone")),
        )
        for bad in variations:
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "combine blocks"):
                summarize((bad,), ORIGIN, ORIGIN + 2)


class WeightingTests(unittest.TestCase):
    def test_analog_targets_at_reference_and_band_edges(self):
        expected = {
            "A": (-19.142776944083487, 0., .9633008928374265, -2.4917867314574713, -6.706266206371466),
            "C": (-.2996358389366047, 0., -.825987182620731, -4.405456505121191, -8.63459685730236),
            "Z": (0.,) * 5,
        }
        for name, target in expected.items():
            for frequency, reference in zip((100, 1000, 4000, 10000, 16000), target):
                with self.subTest(name=name, frequency=frequency):
                    self.assertAlmostEqual(analog_weighting_db(name, F(frequency)), reference, places=11)
        self.assertEqual(analog_weighting_db("C", F(0)), -math.inf)
        self.assertEqual(analog_weighting_db("Z", F(0)), 0.)

    def test_bilinear_weighting_matches_literal_frequency_replay(self):
        expected = {
            "A": (-19.146937362744012, 0., .925568679294637, -3.707940252663144, -13.140469038366792),
            "C": (-.29947017390904923, 0., -.8658374145944205, -5.623644813092417, -15.070261488918987),
        }
        for name, gains in expected.items():
            profile = bilinear_weighting(name, F(FS))
            self.assertEqual(profile.checked_band_hz, (F(20), F(4000)))
            for f, wanted in zip((100, 1000, 4000, 10000, 16000), gains):
                with self.subTest(name=name, f=f):
                    got = 20 * math.log10(abs(frequency_response(profile.design, F(f))))
                    self.assertAlmostEqual(got, wanted, places=9)
            f = F(16000)
            error = gains[-1] - analog_weighting_db(name, f)
            self.assertLess(error, -6.4)
        self.assertIsNone(bilinear_weighting("A", F(96000)).checked_band_hz)

    def test_declared_gain_weights_pressure_before_each_level_calculation(self):
        profile = synthetic_sos(Biquad(.5, 0., 0., 0., 0.))
        block = feed(stream(weighting=profile), (2., -2., 2.))
        report = summarize((block,), ORIGIN, ORIGIN + 3, weighting=profile)
        self.assertEqual(report.observed_mean_square_pa2, 1)
        self.assertEqual(block.channels[0].sample_peak.pressure_pa, 1.)
        self.assertAlmostEqual(report.interval_leq_db, 93.97940008672037, places=12)
        self.assertAlmostEqual(float(block.channels[0].fast_end.mean_square_pa2), -math.expm1(-3/6000), places=15)

    def test_weighting_state_is_invariant_to_partitions_and_resets_with_detectors(self):
        samples = tuple(math.sin(math.tau * n / 11) for n in range(28))
        for name in ("A", "C"):
            with self.subTest(name=name):
                profile = bilinear_weighting(name, F(FS))
                baseline = feed(stream(weighting=profile), samples)
                meter = stream(weighting=profile)
                blocks = tuple(feed(meter, part) for part in (samples[:4], samples[4:13], samples[13:]))
                kwargs = dict(weighting=profile)
                self.assertEqual(summarize(blocks, ORIGIN, ORIGIN + 28, **kwargs),
                                 summarize((baseline,), ORIGIN, ORIGIN + 28, **kwargs))
                self.assertEqual(blocks[-1].channels[0].slow_end, baseline.channels[0].slow_end)
                reset = replace(EPOCH, epoch_id="after", origin_sample=ORIGIN)
                meter.reset_epoch(reset)
                after = feed(meter, samples, epoch=reset)
                self.assertEqual(after.channels, baseline.channels)

    def test_filter_failure_does_not_commit_any_weighting_or_pressure_state(self):
        profile = synthetic_sos(Biquad(2., 1., 0., 0., 0.))
        trial, clean = stream(weighting=profile), stream(weighting=profile)
        self.assertEqual(feed(trial, (.25, .5)), feed(clean, (.25, .5)))
        with self.assertRaises(ValueError):
            feed(trial, (.5, 1e308))
        self.assertEqual(trial.next_sample, ORIGIN + 2)
        self.assertEqual(feed(trial, (-.5, .125)), feed(clean, (-.5, .125)))

    def test_weighting_rate_revision_and_profile_require_valid_metadata(self):
        for kwargs in ({"revision": ""}, {"design": None}, {"name": "B"}, {"name": "Z"},
                       {"checked_band_hz": (F(1), F(25000))}, {"checked_band_hz": (F(100), F(20))}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                replace(bilinear_weighting("C", F(FS)), **kwargs)
        with self.assertRaises(ValueError):
            bilinear_weighting("A", F(2000))
        with self.assertRaisesRegex(ValueError, "rate"):
            stream(weighting=bilinear_weighting("A", F(96000)))
        meter = stream(weighting=bilinear_weighting("A", F(FS)))
        other = replace(EPOCH, epoch_id="reconfigured", rate_hz=F(96000))
        with self.assertRaises(ValueError):
            meter.reset_epoch(other)
        self.assertEqual(meter.next_sample, ORIGIN)
        meter.reset_epoch(other, weighting=Z_WEIGHTING, calibration_id="new calibration")
        block = feed(meter, (1., -1.), epoch=other)
        self.assertEqual((block.weighting, block.calibration_id), (Z_WEIGHTING, "new calibration"))


if __name__ == "__main__":
    unittest.main()
