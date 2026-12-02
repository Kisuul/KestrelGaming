"""Fixtures for localized error, clocked support, mix power, and rating weights."""

from dataclasses import replace
from fractions import Fraction as F
from math import isfinite, isinf, nextafter
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in (
    "audio-perceptual-quality", "audio-channel-mapping", "audio-codec-artifacts",
    "audio-dropout-detection", "audio-oscilloscope", "audio-surround-analysis",
    "audio-phase-coherence", "audio-power-spectral-density", "audio-rms-crest-factor",
    "audio-timebase-sync",
):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_channel_mapping import ChannelLayout, ChannelMatrix
from reference_dropout_detection import FrameInterval
from reference_oscilloscope import CaptureWindow, ScopeEpoch
from reference_perceptual_quality import (
    CaptureTrack, RatingDesign, RatingTrial, aggregate_ratings, analyze_error,
)


START = 2**60 + 63
RATE = F(48_000)
SCALE_POWER = 100**2
STEREO = ("FL", "FR")


def capture(planes, *, start=START, chunks=None, channels=("FC",), tap="reference",
            rate=RATE, clock="corrected clock", epoch_id="test epoch", units="PCM counts"):
    epoch = ScopeEpoch(epoch_id, 0, F(rate), clock, tap, units, channels)
    spans = ((0, len(planes[0])),) if chunks is None else chunks
    windows = tuple(CaptureWindow(epoch, start + first, tuple(plane[first:stop] for plane in planes))
                    for first, stop in spans)
    return CaptureTrack(epoch, windows)


def inspect(reference, degraded, *, frames=100, width=10, offset=0, first=START,
            mix=None, power_reference=SCALE_POWER):
    return analyze_error(reference, degraded, interval=FrameInterval(first, first + frames),
                         window_frames=width, offset_samples=offset, alignment_id="measured event",
                         power_reference=power_reference, mix=mix)


def mix_plan(*weights):
    return ChannelMatrix(ChannelLayout(STEREO), ChannelLayout(("FC",)), (weights,), "mono comparison")


def rating_design(weights=(("easy", 1), ("hard", 1)), systems=("A", "B"), bounds=(1, 5)):
    return RatingDesign("quality study", "declared rating procedure", "declared scale",
                        bounds, systems, weights)


def ratings():
    cells = {"A": {"easy": (5,), "hard": (2,) * 9}, "B": {"easy": (4,) * 9, "hard": (1,)}}
    return tuple(RatingTrial(f"{system}-{clip}-{index}", system, clip, f"listener-{index}", rating)
                 for system, clips in cells.items() for clip, scores in clips.items()
                 for index, rating in enumerate(scores))


class ErrorWindowTests(unittest.TestCase):
    def setUp(self):
        self.samples = tuple(index % 5 for index in range(100))
        self.reference = capture((self.samples,))
        self.spread = capture((tuple(value + 1 for value in self.samples),), tap="test")
        self.spike = (*self.samples[:-1], self.samples[-1] + 10)
        self.focused = capture((self.spike,), tap="test")

    def test_equal_whole_power_and_different_worst_windows(self):
        spread = inspect(self.reference, self.spread)
        focused = inspect(self.reference, self.focused)
        self.assertEqual(spread.whole.channel_mean_squares, (F(1),))
        self.assertEqual(focused.whole.channel_mean_squares, (F(1),))
        self.assertEqual(focused.whole.channel_levels_db, (-40.0,))
        self.assertEqual(spread.worst_channel_windows("FC"), tuple(w.interval for w in spread.windows))
        self.assertEqual(tuple(w.channel_levels_db for w in spread.windows), ((-40.0,),) * 10)
        self.assertEqual(focused.worst_channel_windows("FC"), (FrameInterval(START + 90, START + 100),))
        self.assertEqual(focused.windows[-1].channel_levels_db, (-30.0,))
        self.assertIsNone(focused.trailing)

    def test_signed_alignment_at_a_large_origin(self):
        for offset in (3, -3):
            with self.subTest(offset=offset):
                shifted = capture((self.spike,), start=START + offset, tap="test")
                result = inspect(self.reference, shifted, offset=offset)
                self.assertEqual(result.offset_samples, offset)
                self.assertEqual(result.alignment_id, "measured event")
                self.assertEqual(result.whole.paired_frames, 100)
                self.assertEqual(result.whole.channel_mean_squares, (F(1),))
                self.assertEqual(result.worst_channel_windows("FC"), (FrameInterval(START + 90, START + 100),))
                wrong = inspect(self.reference, shifted, offset=-offset)
                self.assertEqual(wrong.whole.paired_frames, 94)
                self.assertIsNone(wrong.whole.channel_mean_squares)

    def test_missing_endpoint_keeps_coverage_and_measured_zero_distinct(self):
        shifted = capture((self.spike,), start=START + 3, chunks=((0, 99),), tap="test")
        result = inspect(self.reference, shifted, offset=3)
        self.assertEqual((result.whole.reference_frames, result.whole.degraded_frames, result.whole.paired_frames),
                         (100, 99, 99))
        self.assertIsNone(result.whole.channel_mean_squares)
        self.assertIsNone(result.whole.channel_levels_db)
        last = result.windows[-1]
        self.assertEqual((last.reference_frames, last.degraded_frames, last.paired_frames), (10, 9, 9))
        self.assertFalse(last.complete)
        self.assertIsNone(last.channel_mean_squares)
        self.assertEqual(result.worst_channel_windows("FC"), tuple(w.interval for w in result.windows[:9]))
        level, = result.windows[0].channel_levels_db
        self.assertTrue(isinf(level) and level < 0)

    def test_count_actual_pairs_through_different_interior_gaps(self):
        reference = capture(((0,) * 10,), chunks=((0, 4), (5, 10)))
        degraded = capture(((1,) * 10,), chunks=((0, 6), (7, 10)), tap="test")
        result = inspect(reference, degraded, frames=10, width=5)
        self.assertEqual((result.whole.reference_frames, result.whole.degraded_frames, result.whole.paired_frames),
                         (9, 9, 8))
        self.assertEqual(tuple(w.paired_frames for w in result.windows), (4, 4))
        self.assertIsNone(result.whole.mean_channel_power)
        self.assertEqual(result.worst_channel_windows("FC"), ())

    def test_short_tail_contributes_to_whole_and_stays_out_of_peak_windows(self):
        reference = capture(((0,) * 101,))
        degraded = capture(((0,) * 100 + (10,),), tap="test")
        result = inspect(reference, degraded, frames=101)
        self.assertEqual(result.whole.channel_mean_squares, (F(100, 101),))
        self.assertEqual(result.trailing.interval, FrameInterval(START + 100, START + 101))
        self.assertEqual(result.trailing.channel_mean_squares, (F(100),))
        self.assertTrue(all(w.channel_mean_squares == (0,) for w in result.windows))
        self.assertEqual(result.worst_channel_windows("FC"), tuple(w.interval for w in result.windows))

        short = inspect(reference, degraded, first=START + 100, frames=1)
        self.assertEqual(short.windows, ())
        self.assertEqual(short.whole, short.trailing)
        self.assertEqual(short.worst_channel_windows("FC"), ())

    def test_declared_request_crops_observed_frames_at_both_ends(self):
        result = inspect(self.reference, self.focused, first=START + 2, frames=97, width=13)
        self.assertEqual(result.whole.paired_frames, 97)
        self.assertEqual(result.whole.channel_mean_squares, (0,))
        self.assertEqual(len(result.windows), 7)
        self.assertEqual(result.trailing.interval, FrameInterval(START + 93, START + 99))

    def test_require_valid_tracks_epoch_and_power_reference(self):
        block, = self.reference.windows
        empty = capture(((0,) * 100,), chunks=(), tap="test")
        result = inspect(self.reference, empty)
        self.assertEqual((result.whole.reference_frames, result.whole.degraded_frames, result.whole.paired_frames),
                         (100, 0, 0))
        self.assertIsNone(result.whole.channel_mean_squares)
        for make_invalid in (
            lambda: replace(self.reference, windows=(block, block)),
            lambda: replace(self.reference, windows=self.spread.windows),
            lambda: inspect(self.reference, capture((self.spike,), clock="another clock")),
            lambda: inspect(self.reference, capture((self.spike,), epoch_id="separate epoch")),
            lambda: inspect(self.reference, capture((self.spike,), rate=16_000)),
            lambda: inspect(self.reference, capture((self.spike,), units="volts")),
            lambda: inspect(self.reference, capture((self.spike,), channels=("FL",))),
            lambda: inspect(self.reference, self.spread, power_reference=0),
            lambda: inspect(self.reference, self.spread, frames=4097),
            lambda: inspect(self.reference, self.spread, width=True),
            lambda: inspect(self.reference, self.spread, offset=F(1, 2)),
        ):
            with self.subTest(make_invalid=make_invalid):
                with self.assertRaises(ValueError):
                    make_invalid()


class ChannelControlTests(unittest.TestCase):
    def test_mix_before_squaring_and_match_degraded_channels_by_label(self):
        reference = capture(((8, 8), (-2, -2)), channels=STEREO)
        degraded = capture(((-12, -12), (18, 18)), channels=("FR", "FL"), tap="test")
        equal = inspect(reference, degraded, frames=2, width=1, mix=mix_plan(F(1, 2), F(1, 2)))
        self.assertEqual(equal.whole.channel_mean_squares, (100, 100))
        self.assertEqual(equal.whole.mean_channel_power, 100)
        self.assertEqual(equal.whole.channel_levels_db, (-20.0, -20.0))
        self.assertEqual(equal.whole.mix_mean_squares, (0,))
        self.assertEqual(equal.whole.mix_levels_db, (-float("inf"),))
        self.assertEqual(equal.worst_mix_windows("FC"), tuple(w.interval for w in equal.windows))
        unequal = inspect(reference, degraded, frames=2, width=1, mix=mix_plan(F(3, 4), F(1, 4)))
        self.assertEqual(unequal.whole.mix_mean_squares, (25,))
        self.assertEqual(unequal.whole.mix_mean_squares[0] / SCALE_POWER, F(1, 400))

    def test_preserve_original_error_when_the_gain_is_part_of_the_test(self):
        reference = capture(((-1, 1),))
        degraded = capture(((-0.5, 0.5),), tap="test")
        matched = capture(((-1, 1),), tap="gain adjusted")
        self.assertEqual(inspect(reference, degraded, frames=2).whole.channel_mean_squares, (F(1, 4),))
        self.assertEqual(inspect(reference, matched, frames=2).whole.channel_mean_squares, (0,))

    def test_avoid_overflow_in_differences_and_mix(self):
        value = sys.float_info.max
        reference = capture(((-value,), (value,)), channels=STEREO)
        degraded = capture(((value,), (-value,)), channels=STEREO, tap="test")
        result = inspect(reference, degraded, frames=1, width=1, mix=mix_plan(F(1, 2), F(1, 2)))
        self.assertEqual(result.whole.channel_mean_squares, ((2 * F(value))**2,) * 2)
        self.assertTrue(all(isfinite(level) for level in result.whole.channel_levels_db))
        self.assertEqual(result.whole.mix_mean_squares, (0,))

    def test_choose_worst_window_by_exact_power(self):
        reference = capture(((0, 0),))
        degraded = capture(((1.0, nextafter(1.0, 2.0)),), tap="test")
        result = inspect(reference, degraded, frames=2, width=1, power_reference=2**100)
        self.assertEqual(result.windows[0].channel_levels_db, result.windows[1].channel_levels_db)
        self.assertEqual(result.worst_channel_windows("FC"), (FrameInterval(START + 1, START + 2),))

    def test_hold_mix_values_on_missing_support_and_require_layout_order(self):
        reference = capture(((0, 0), (0, 0)), channels=STEREO)
        degraded = capture(((1,), (1,)), channels=STEREO, tap="test")
        mix = mix_plan(F(1, 2), F(1, 2))
        result = inspect(reference, degraded, frames=2, width=1, mix=mix)
        self.assertIsNone(result.whole.mix_mean_squares)
        self.assertEqual(result.worst_mix_windows("FC"), (FrameInterval(START, START + 1),))
        wrong_order = replace(mix, source=ChannelLayout(("FR", "FL")))
        with self.assertRaisesRegex(ValueError, "ordered"):
            inspect(reference, degraded, frames=2, mix=wrong_order)


class RatingTests(unittest.TestCase):
    def test_pooled_and_fixed_clip_means_reverse_the_ranking(self):
        result = aggregate_ratings(rating_design(), ratings())
        a, b = result.systems
        self.assertEqual((a.pooled_mean, b.pooled_mean), (F(23, 10), F(37, 10)))
        self.assertEqual((a.target_weighted_mean, b.target_weighted_mean), (F(7, 2), F(5, 2)))
        self.assertEqual((a.observed, b.observed), (10, 10))
        self.assertEqual(tuple((clip.observed, clip.mean) for clip in a.clips), ((1, 5), (9, 2)))
        self.assertEqual(tuple((clip.observed, clip.mean) for clip in b.clips), ((9, 4), (1, 1)))
        self.assertEqual(result.trials, ratings())
        self.assertEqual(result.design.method_id, "declared rating procedure")

    def test_explicit_unequal_weights_are_common_across_systems(self):
        design = rating_design((("easy", 1), ("hard", 3)))
        a, b = aggregate_ratings(design, ratings()).systems
        self.assertEqual((a.target_weighted_mean, b.target_weighted_mean), (F(11, 4), F(7, 4)))
        self.assertEqual((a.target_weight_coverage, b.target_weight_coverage), (1, 1))

    def test_positive_weight_cell_with_no_scores_holds_the_target_mean(self):
        inputs = tuple(replace(row, rating=None, absence_reason="playback failed")
                       if row.system_id == "A" and row.clip_id == "hard" else row for row in ratings())
        a, b = aggregate_ratings(rating_design(), inputs).systems
        self.assertEqual((a.observed, a.absent, a.pooled_mean), (1, 9, 5))
        self.assertEqual(a.target_weight_coverage, F(1, 2))
        self.assertIsNone(a.clips[1].mean)
        self.assertIsNone(a.target_weighted_mean)
        self.assertEqual(b.target_weighted_mean, F(5, 2))

    def test_zero_weight_keeps_observed_cell_in_the_pooled_result(self):
        design = rating_design((("easy", 1), ("hard", 0)))
        a, _ = aggregate_ratings(design, ratings()).systems
        self.assertEqual(a.pooled_mean, F(23, 10))
        self.assertEqual(a.target_weighted_mean, 5)
        without_hard = tuple(row for row in ratings() if row.system_id != "A" or row.clip_id != "hard")
        a, _ = aggregate_ratings(design, without_hard).systems
        self.assertEqual(a.target_weight_coverage, 1)
        self.assertEqual(a.target_weighted_mean, 5)
        self.assertIsNone(a.clips[1].mean)

    def test_all_empty_cells_keep_the_declared_system_and_clip_order(self):
        design = rating_design((("hard", 3), ("easy", 1)), ("B", "A"))
        result = aggregate_ratings(design, ())
        self.assertEqual(tuple(system.system_id for system in result.systems), ("B", "A"))
        for system in result.systems:
            self.assertEqual(tuple(clip.clip_id for clip in system.clips), ("hard", "easy"))
            self.assertEqual((system.observed, system.absent, system.target_weight_coverage), (0, 0, 0))
            self.assertIsNone(system.target_weighted_mean)
            self.assertIsNone(system.pooled_mean)

    def test_count_zero_rating_as_observed(self):
        design = rating_design((("easy", 1),), ("A",), (0, 100))
        trial = RatingTrial("t", "A", "easy", "listener", 0)
        result, = aggregate_ratings(design, (trial,)).systems
        self.assertEqual(result.observed, 1)
        self.assertEqual(result.pooled_mean, 0)
        self.assertEqual(result.target_weight_coverage, 1)
        self.assertEqual(result.target_weighted_mean, 0)

    def test_validate_weights_scores_and_trial_identity(self):
        record = ratings()[0]
        for bad_input in (
            lambda: rating_design((("easy", 0),)),
            lambda: rating_design((("easy", 1), ("easy", 1))),
            lambda: rating_design((("easy", 1), ("hard", -1))),
            lambda: rating_design(systems=("A", "A")),
            lambda: rating_design(bounds=(5, 1)),
            lambda: replace(record, rating=None),
            lambda: replace(record, absence_reason="unexpected exclusion"),
            lambda: replace(record, rating=float("nan")),
            lambda: aggregate_ratings(rating_design(), (record, record)),
            lambda: aggregate_ratings(rating_design(), (replace(record, clip_id="other"),)),
            lambda: aggregate_ratings(rating_design(), (replace(record, system_id="C"),)),
            lambda: aggregate_ratings(rating_design(), (replace(record, rating=6),)),
        ):
            with self.subTest(bad_input=bad_input):
                with self.assertRaises(ValueError):
                    bad_input()


if __name__ == "__main__":
    unittest.main()
