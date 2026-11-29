"""Codec presentation intervals, alignment, transient residuals, and matched band power."""

from dataclasses import replace
from fractions import Fraction as F
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in (
    "audio-codec-artifacts", "audio-cross-correlation", "audio-dropout-detection", "audio-oscilloscope",
    "audio-phase-coherence", "audio-power-spectral-density", "audio-rms-crest-factor",
    "audio-stereo-correlation", "audio-timebase-sync",
):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_codec_artifacts import (
    DecodeTiming, DecodedWindow, align_codec_capture, measure_band_power, measure_residual,
)
from reference_cross_correlation import LagProfile, correlate_captures
from reference_dropout_detection import FrameInterval
from reference_oscilloscope import CaptureWindow, MAX_HISTORY_FRAMES, MAX_SAMPLE_INDEX, ScopeEpoch
from reference_timebase import SampleRate, convert_rate_offset


O = 2**60 + 17
SOURCE = ScopeEpoch("comparison", O - 1024, F(48000), "media-clock", "source", "FS", ("M",))
DECODED = replace(SOURCE, tap_id="decoder")
SOURCE_AMPLITUDES = (.5, -.25, 0., .125, .625, 0., -.5, .25)


def raw_timing(size, start=O):
    return DecodeTiming(size, FrameInterval(0, size), FrameInterval(0, size), start)


def paired(reference, measurement, *, start=O, presented=None, delay=0, epoch=SOURCE):
    original = CaptureWindow(epoch, start, (reference,))
    timing = raw_timing(len(measurement), start if presented is None else presented)
    decoded_epoch = replace(epoch, tap_id="decoder")
    decoded = DecodedWindow(decoded_epoch, timing, 0, (measurement,))
    return align_codec_capture(original, decoded, reference_channel="M", decoded_channel="M", delay_samples=delay)


class AlignmentTests(unittest.TestCase):
    def test_crop_and_positive_delay_give_exact_common_support(self):
        source = CaptureWindow(SOURCE, O, (SOURCE_AMPLITUDES,))
        timing = DecodeTiming(8, FrameInterval(2, 6), FrameInterval(0, 8), O + 5)
        samples = (-.75, .875) + SOURCE_AMPLITUDES[2:6] + (-.75, .875)
        window = DecodedWindow(DECODED, timing, 0, (samples,))
        pair = align_codec_capture(source, window, reference_channel="M", decoded_channel="M", delay_samples=3)
        self.assertEqual(pair.decoded_raw_window, FrameInterval(0, 8))
        self.assertEqual(pair.decoded_presented_window, FrameInterval(O + 5, O + 9))
        self.assertEqual(pair.reference_support, FrameInterval(O + 2, O + 6))
        self.assertEqual(pair.decoded_support, FrameInterval(O + 5, O + 9))
        self.assertEqual(pair.reference_unpaired, (FrameInterval(O, O + 2), FrameInterval(O + 6, O + 8)))
        self.assertEqual(pair.decoded_excluded_raw, (FrameInterval(0, 2), FrameInterval(6, 8)))
        self.assertEqual(measure_residual(pair).residual, (0, 0, 0, 0))

        wrong = align_codec_capture(source, window, reference_channel="M", decoded_channel="M", delay_samples=-3)
        self.assertIsNone(wrong.reference_support)
        self.assertEqual(wrong.reference_unpaired, (FrameInterval(O, O + 8),))
        self.assertEqual(wrong.decoded_unpaired, (FrameInterval(O + 5, O + 9),))
        self.assertIsNone(measure_residual(wrong))
        self.assertIsNone(measure_band_power(wrong, band_hz=(0, 24000), window=(1,) * 8))

    def test_negative_delay_moves_a_decoded_early_copy_forward(self):
        example = paired(SOURCE_AMPLITUDES, SOURCE_AMPLITUDES, presented=O - 2, delay=-2)
        self.assertEqual(example.reference_support, FrameInterval(O, O + 8))
        self.assertEqual(example.decoded_support, FrameInterval(O - 2, O + 6))
        self.assertEqual(measure_residual(example).residual_mean_square, 0)

    def test_decoded_unpaired_edges_are_in_presentation_coordinates(self):
        x = SOURCE_AMPLITUDES
        y = (.125,) * 5 + x[:7]
        record = paired(x, y, presented=O - 2, delay=3)
        self.assertEqual(record.reference_support, FrameInterval(O, O + 7))
        self.assertEqual(record.decoded_support, FrameInterval(O + 3, O + 10))
        self.assertEqual(record.reference_unpaired, (FrameInterval(O + 7, O + 8),))
        self.assertEqual(record.decoded_unpaired, (FrameInterval(O - 2, O + 3),))

    def test_applied_opus_trim_matches_full_packet_coordinates(self):
        target = FrameInterval(312, 48312)
        original = CaptureWindow(SOURCE, O + 11998, ((0., 0., .75, 0.),))
        presliced = DecodeTiming(48960, target, target, O)
        full = replace(presliced, returned_raw=FrameInterval(0, 48960))
        by_return = DecodedWindow(DECODED, presliced, 11998, original.planes)
        by_packet = DecodedWindow(DECODED, full, 312 + 11998, original.planes)
        first = align_codec_capture(original, by_return, reference_channel="M", decoded_channel="M")
        second = align_codec_capture(original, by_packet, reference_channel="M", decoded_channel="M")
        self.assertEqual(first.decoded_raw_window, FrameInterval(12310, 12314))
        self.assertEqual(first.decoded_raw_window, second.decoded_raw_window)
        self.assertEqual(first.reference_support, FrameInterval(O + 11998, O + 12002))
        self.assertEqual(first.timing.missing_from_return_raw, ())
        self.assertEqual(measure_residual(first), measure_residual(second))
        self.assertEqual(measure_residual(first).decoded_peak.sample, O + 12000)

    def test_extra_skip_leaves_missing_presentation_instead_of_rebasing_the_buffer(self):
        timing = DecodeTiming(48960, FrameInterval(312, 48312), FrameInterval(624, 48312), O)
        self.assertEqual(timing.missing_from_return_raw, (FrameInterval(312, 624),))
        decoded = DecodedWindow(DECODED, timing, 0, ((.75, -.5),))
        original = CaptureWindow(SOURCE, O + 312, ((.75, -.5),))
        pair = align_codec_capture(original, decoded, reference_channel="M", decoded_channel="M")
        self.assertEqual(pair.reference_support, FrameInterval(O + 312, O + 314))
        self.assertEqual(measure_residual(pair).residual_mean_square, 0)

    def test_aac_returned_padding_is_outside_presentation(self):
        timing = DecodeTiming(49152, FrameInterval(1024, 49024), FrameInterval(1024, 49152), O)
        tail = (.25, -.125, 0., .5)
        original = CaptureWindow(SOURCE, O + 47996, (tail,))
        decoded = DecodedWindow(DECODED, timing, 47996, (tail + (.9,) * 4,))
        pair = align_codec_capture(original, decoded, reference_channel="M", decoded_channel="M")
        self.assertEqual((timing.returned_raw.frames, timing.presentation_raw.frames), (48128, 48000))
        self.assertEqual(pair.decoded_excluded_raw, (FrameInterval(49024, 49028),))
        self.assertEqual(pair.decoded_support, FrameInterval(O + 47996, O + 48000))
        self.assertEqual(measure_residual(pair).residual_mean_square, 0)

    def test_priming_only_window_has_no_measurable_support(self):
        timing = DecodeTiming(20, FrameInterval(6, 18), FrameInterval(0, 20), O)
        decoded = DecodedWindow(DECODED, timing, 1, ((.5, .5),))
        source = CaptureWindow(SOURCE, O, ((.5, .5),))
        pair = align_codec_capture(source, decoded, reference_channel="M", decoded_channel="M")
        self.assertEqual(pair.decoded_excluded_raw, (FrameInterval(1, 3),))
        self.assertEqual(pair.reference_unpaired, (FrameInterval(O, O + 2),))
        self.assertEqual(pair.decoded_unpaired, ())
        self.assertIsNone(pair.decoded_presented_window)
        self.assertIsNone(measure_residual(pair))

    def test_returned_raw_can_miss_both_edges(self):
        original = FrameInterval(2, 12)
        shortened = DecodeTiming(16, original, FrameInterval(4, 10), O)
        self.assertEqual(shortened.missing_from_return_raw, (FrameInterval(2, 4), FrameInterval(10, 12)))
        self.assertEqual(replace(shortened, returned_raw=FrameInterval(0, 1)).missing_from_return_raw, (original,))

    def test_channel_selection_uses_labels_from_each_capture(self):
        a = replace(SOURCE, channel_ids=("L", "R"))
        b = replace(DECODED, channel_ids=("right", "left"))
        left, right = (.25, -.125), (.75, .5)
        original = CaptureWindow(a, O, (left, right))
        decoded = DecodedWindow(b, raw_timing(2), 0, (right, left))
        pair = align_codec_capture(original, decoded, reference_channel="L", decoded_channel="left")
        self.assertEqual((pair.reference_channel, pair.decoded_channel), ("L", "left"))
        self.assertEqual(measure_residual(pair).residual_mean_square, 0)
        with self.assertRaisesRegex(ValueError, "channel ID"):
            align_codec_capture(original, decoded, reference_channel="L", decoded_channel="L")

    def test_incompatible_epochs_and_invalid_delays_reject(self):
        original = CaptureWindow(SOURCE, O, ((.5,),))
        bad_epochs = (
            replace(DECODED, clock_domain="unmapped"), replace(DECODED, epoch_id="other"),
            replace(DECODED, rate_hz=F(44100)), replace(DECODED, origin_sample=O - 1),
            replace(DECODED, units="volts"),
        )
        for bad in bad_epochs:
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "before pairing"):
                align_codec_capture(original, DecodedWindow(bad, raw_timing(1), 0, ((.5,),)),
                                    reference_channel="M", decoded_channel="M")
        decoded = DecodedWindow(DECODED, raw_timing(1), 0, ((.5,),))
        for bad in (True, F(5733, 20), 1.0, MAX_SAMPLE_INDEX + 1):
            with self.subTest(delay=bad), self.assertRaisesRegex(ValueError, "declared delay"):
                align_codec_capture(original, decoded, reference_channel="M", decoded_channel="M", delay_samples=bad)
        self.assertEqual(convert_rate_offset(312, SampleRate(48000), SampleRate(44100)), F(5733, 20))

    def test_invalid_raw_metadata_and_block_geometry_reject(self):
        exact = raw_timing(2)
        with self.assertRaisesRegex(ValueError, "within the full decode"):
            replace(exact, full_decode_frames=1)
        with self.assertRaisesRegex(ValueError, "presentation start"):
            replace(exact, presentation_start_sample=MAX_SAMPLE_INDEX - 1)
        for bad in (((math.nan,),), ((True,),), ((),), ((0.0,) * (MAX_HISTORY_FRAMES + 1),)):
            with self.subTest(size=len(bad[0])), self.assertRaises(ValueError):
                DecodedWindow(DECODED, exact, 0, bad)
        with self.assertRaisesRegex(ValueError, "returned offset"):
            DecodedWindow(DECODED, exact, 1, ((0., 0.),))
        with self.assertRaisesRegex(ValueError, "precedes"):
            DecodedWindow(DECODED, replace(exact, presentation_start_sample=SOURCE.origin_sample - 1), 0, ((0.,),))

    def test_exact_index_limit_and_disjoint_extreme_delay(self):
        high = MAX_SAMPLE_INDEX - 2
        short = paired((.5, .75), (.5, .75), start=high)
        self.assertEqual(short.decoded_support.end_sample_exclusive, MAX_SAMPLE_INDEX)
        self.assertEqual(measure_residual(short).residual_mean_square, 0)
        disjoint = paired((.5,), (.5,), delay=MAX_SAMPLE_INDEX)
        self.assertIsNone(disjoint.decoded_support)


class ResidualTests(unittest.TestCase):
    def test_shifted_tone_null_and_periodic_lag_ambiguity(self):
        periodic = (.25, 0., -.25, 0.) * 16
        delayed = (0., .25, 0., -.25) * 16
        unadjusted = measure_residual(paired(periodic, delayed))
        self.assertEqual(unadjusted.residual_mean_square, F(1, 16))
        corrected = measure_residual(paired(periodic, delayed, delay=1))
        self.assertEqual(corrected.reference_interval, FrameInterval(O, O + 63))
        self.assertEqual(corrected.decoded_interval, FrameInterval(O + 1, O + 64))
        self.assertTrue(all(sample == 0 for sample in corrected.residual))
        first, second = CaptureWindow(SOURCE, O, (periodic,)), CaptureWindow(DECODED, O, (delayed,))
        result = correlate_captures(first, second, LagProfile((-7, 7), 32, score_mode="cosine"),
                                    reference_channel="M", measurement_channel="M")
        self.assertEqual(tuple(peak.delay_samples for peak in result.peaks), (-7, -3, 1, 5))

    def test_two_markers_reveal_inconsistent_fixed_delay(self):
        original, decoded = [0.] * 64, [0.] * 64
        original[15], original[43] = .75, -.5
        decoded[18], decoded[47] = .75, -.5
        first, second = FrameInterval(O + 12, O + 22), FrameInterval(O + 40, O + 50)
        zero = paired(original, decoded)
        delays = []
        for span in (first, second):
            result = measure_residual(zero, interval=span)
            delays.append(result.decoded_peak.sample - result.reference_peak.sample)
        self.assertEqual(delays, [3, 4])
        translated = paired(original, decoded, delay=3)
        self.assertEqual(measure_residual(translated, interval=first).residual_mean_square, 0)
        self.assertGreater(measure_residual(translated, interval=second).residual_mean_square, 0)

    def test_quiet_pre_post_windows_keep_absolute_residual_and_undefined_relative_ratio(self):
        source = [0.] * 32
        source[16] = .75
        measured = source.copy()
        measured[15:18] = [.125, .625, -.0625]
        pair = paired(source, measured)
        start, end = FrameInterval(O + 12, O + 16), FrameInterval(O + 17, O + 21)
        before = measure_residual(pair, interval=start, full_scale_amplitude=1)
        after = measure_residual(pair, interval=end, full_scale_amplitude=1)
        self.assertEqual(before.residual, (0, 0, 0, F(1, 8)))
        self.assertEqual(after.residual, (-F(1, 16), 0, 0, 0))
        self.assertEqual((before.residual_mean_square, after.residual_mean_square), (F(1, 256), F(1, 1024)))
        self.assertAlmostEqual(before.residual_dbfs, -24.082399653118497, places=12)
        self.assertAlmostEqual(after.residual_dbfs, -30.102999566398122, places=12)
        self.assertIsNone(before.residual_to_reference_power)
        self.assertIsNone(after.residual_to_reference_power)
        impulse = measure_residual(pair)
        self.assertEqual((impulse.reference_peak.sample, impulse.decoded_peak.sample), (O + 16, O + 16))
        self.assertEqual((impulse.reference_peak.value, impulse.decoded_peak.value), (.75, .625))

    def test_incomplete_window_is_unavailable(self):
        pair = paired((.5, -.5, 0.), (.5, -.5, 0.))
        for span in (FrameInterval(O - 1, O + 2), FrameInterval(O + 1, O + 4)):
            with self.subTest(span=span):
                self.assertIsNone(measure_residual(pair, interval=span))
                self.assertIsNone(measure_band_power(pair, band_hz=(0, 10000), window=(1.,) * 3, interval=span))

    def test_peaks_keep_polarity_ties_and_unshifted_decoded_clock(self):
        pair = paired((-.5, .5, .25), (-.5, .5, .25), presented=O + 2, delay=2)
        result = measure_residual(pair)
        self.assertEqual((result.reference_peak.sample, result.reference_peak.value), (O, -.5))
        self.assertEqual((result.decoded_peak.sample, result.decoded_peak.value), (O + 2, -.5))

    def test_dbfs_uses_explicit_amplitude_scale_and_silent_status(self):
        pair = paired((2,), (1,))
        result = measure_residual(pair, full_scale_amplitude=4)
        self.assertEqual(result.residual, (-1,))
        self.assertEqual(result.residual_to_reference_power, F(1, 4))
        self.assertAlmostEqual(result.residual_dbfs, 10 * math.log10(1/16))
        self.assertIsNone(measure_residual(pair).residual_dbfs)
        for bad in (0, -1, False, math.inf, math.nan):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                measure_residual(pair, full_scale_amplitude=bad)
        silent = measure_residual(paired((0,), (0,)), full_scale_amplitude=1)
        self.assertEqual(silent.residual_dbfs, -math.inf)
        self.assertIsNone(silent.reference_peak.sample)
        self.assertIsNone(silent.decoded_peak.sample)
        self.assertIsNone(silent.residual_to_reference_power)

    def test_residual_moments_retain_finite_information_outside_binary64_power_range(self):
        for amplitude in (1e308, math.ulp(0.0)):
            with self.subTest(amplitude=amplitude):
                result = measure_residual(paired((amplitude,), (-amplitude,)), full_scale_amplitude=amplitude)
                exact = F(amplitude)
                self.assertEqual(result.residual, (-2*exact,))
                self.assertEqual(result.residual_mean_square, 4*exact**2)
                self.assertEqual(result.residual_to_reference_power, 4)
                self.assertAlmostEqual(result.residual_dbfs, 10 * math.log10(4))


class BandTests(unittest.TestCase):
    def test_matched_tones_keep_low_band_and_show_high_band_change(self):
        half_step = math.sqrt(2)/16
        low = (1/8, half_step, 0., -half_step, -1/8, -half_step, 0., half_step) * 8
        high = (1/4, 0., -1/4, 0.) * 16
        x = tuple(a + b for a, b in zip(low, high))
        y = tuple(a + b/2 for a, b in zip(low, high))
        pair = paired(x, y)
        low_measure = measure_band_power(pair, band_hz=(5625, 6375), window=(1.,) * 64)
        high_measure = measure_band_power(pair, band_hz=(11625, 12375), window=(1.,) * 64)
        self.assertEqual((low_measure.bin_indices, high_measure.bin_indices), ((8,), (16,)))
        self.assertAlmostEqual(float(low_measure.reference_power), 1/128, places=14)
        self.assertAlmostEqual(float(low_measure.decoded_power), 1/128, places=14)
        self.assertAlmostEqual(float(high_measure.reference_power), 1/32, places=14)
        self.assertAlmostEqual(float(high_measure.decoded_power), 1/128, places=14)
        self.assertAlmostEqual(high_measure.change_db, -6.020599913279624, places=12)

    def test_band_membership_uses_exact_rational_bin_centers(self):
        epoch = replace(SOURCE, rate_hz=F(48000000, 1001))
        pair = paired((1.,) * 8, (1.,) * 8, epoch=epoch)
        edge = epoch.rate_hz / 8
        empty = measure_band_power(pair, band_hz=(1, edge), window=(1.,) * 8)
        selected = measure_band_power(pair, band_hz=(edge, 2 * edge), window=(1.,) * 8)
        self.assertEqual(empty.bin_indices, ())
        self.assertIsNone(empty.reference_power)
        self.assertEqual(selected.bin_indices, (1,))

    def test_nyquist_bin_is_included_only_in_final_band(self):
        samples = (.5, -.5) * 4
        pair = paired(samples, samples)
        low = measure_band_power(pair, band_hz=(0, 18000), window=(1.,) * 8)
        high = measure_band_power(pair, band_hz=(18000, 24000), window=(1.,) * 8)
        self.assertEqual((low.bin_indices, high.bin_indices), ((0, 1, 2), (3, 4)))
        self.assertAlmostEqual(float(high.reference_power), .25, places=14)
        self.assertAlmostEqual(float(low.reference_power + high.reference_power), .25, places=14)
        self.assertEqual(high.change_db, 0)

    def test_paired_band_power_uses_the_same_nonrectangular_window(self):
        pair = paired((.25, .5, .75, 1.), (.5, .25, 1., .75))
        result = measure_band_power(pair, band_hz=(0, 24000), window=(1., 0., .5, 0.))
        self.assertAlmostEqual(float(result.reference_power), 13/80, places=14)
        self.assertAlmostEqual(float(result.decoded_power), 2/5, places=14)
        self.assertAlmostEqual(result.change_db, 10 * math.log10(32/13), places=13)

    def test_zero_padding_keeps_whole_band_normalized_power(self):
        x = (.5, 0., -.5, 0.) * 4
        pair = paired(x, x)
        for size in (16, 32, 33):
            with self.subTest(fft_size=size):
                power = measure_band_power(pair, band_hz=(0, 24000), window=(.5,) * 16, nfft=size)
                self.assertEqual(power.fft_size, size)
                self.assertAlmostEqual(float(power.reference_power), .125, places=13)
                self.assertEqual(power.change_db, 0)

    def test_zero_source_and_zero_decoded_powers_have_different_change_status(self):
        quiet, signal = (0.,) * 8, (.5,) * 8
        introduced = measure_band_power(paired(quiet, signal), band_hz=(0, 24000), window=(1.,) * 8)
        muted = measure_band_power(paired(signal, quiet), band_hz=(0, 24000), window=(1.,) * 8)
        self.assertEqual(introduced.reference_power, 0)
        self.assertEqual(muted.decoded_power, 0)
        self.assertIsNone(introduced.change_db)
        self.assertEqual(muted.change_db, -math.inf)

    def test_band_power_scaling_keeps_extreme_input_squares(self):
        for amplitude in (1e308, math.ulp(0.0)):
            result = measure_band_power(paired((amplitude,) * 4, (amplitude,) * 4),
                                        band_hz=(0, 6000), window=(1.,) * 4)
            self.assertEqual(result.bin_indices, (0,))
            self.assertEqual(result.reference_power, F(amplitude)**2)
            self.assertEqual(result.change_db, 0)

    def test_zero_window_weight_masks_large_input_before_band_power(self):
        pair = paired((2.0**600, 1.0), (0.0, 1.0))
        for band, bins, expected in (
            ((0, 24000), (0, 1), F(1)),
            ((0, 12000), (0,), F(1, 2)),
            ((12000, 24000), (1,), F(1, 2)),
        ):
            with self.subTest(band=band):
                result = measure_band_power(pair, band_hz=band, window=(0.0, 1.0), nfft=2)
                self.assertEqual(result.bin_indices, bins)
                self.assertEqual((result.reference_power, result.decoded_power), (expected, expected))
                self.assertEqual(result.change_db, 0.0)

    def test_reciprocal_window_weights_keep_weighted_signal_and_exact_energy(self):
        signal = (2.0**600, 1.0)
        pair = paired(signal, signal)
        weights = (2.0**-600, 1.0)
        expected = 2 / (1 + F(1, 2**1200))
        for band, power in (((0, 24000), expected), ((0, 12000), expected), ((12000, 24000), F(0))):
            with self.subTest(band=band):
                result = measure_band_power(pair, band_hz=band, window=weights, nfft=2)
                self.assertEqual((result.reference_power, result.decoded_power), (power, power))
                self.assertEqual(result.change_db, 0.0 if power else None)

    def test_window_products_can_exceed_the_binary64_exponent_range(self):
        for amplitude in (2.0**800, 2.0**-800):
            with self.subTest(amplitude=amplitude):
                signal = (amplitude,) * 2
                result = measure_band_power(paired(signal, signal), band_hz=(0, 12000), window=signal)
                expected = F(amplitude)**2
                self.assertEqual((result.reference_power, result.decoded_power), (expected, expected))
                self.assertEqual(result.change_db, 0.0)

    def test_narrow_band_preserves_power_after_large_terms_cancel(self):
        large = 2.0**600
        pair = paired((large, 1.0, -large, 0.0), (0.0, 1.0, 0.0, 0.0))
        result = measure_band_power(pair, band_hz=(0, 12000), window=(1.0,) * 4)
        self.assertEqual(result.bin_indices, (0,))
        self.assertEqual((result.reference_power, result.decoded_power), (F(1, 16), F(1, 16)))
        self.assertEqual(result.change_db, 0.0)

    def test_invalid_band_window_and_fft_reject(self):
        pair = paired((.5,) * 4, (.5,) * 4)
        for bad in ((0, 24001), (-1, 100), (10, 10), (True, 200), (0, math.nan)):
            with self.subTest(band=bad), self.assertRaises(ValueError):
                measure_band_power(pair, band_hz=bad, window=(1.,) * 4)
        for bad in ((0.,) * 4, (1.,) * 3, (1., 1., 1., math.inf)):
            with self.subTest(window=bad), self.assertRaises(ValueError):
                measure_band_power(pair, band_hz=(0, 24000), window=bad)
        for bad in (True, 3, 1025):
            with self.subTest(nfft=bad), self.assertRaises(ValueError):
                measure_band_power(pair, band_hz=(0, 24000), window=(1.,) * 4, nfft=bad)
        with self.assertRaisesRegex(ValueError, "at least two"):
            measure_band_power(paired((.5,), (.5,)), band_hz=(0, 24000), window=(1.,))


if __name__ == "__main__":
    unittest.main()
