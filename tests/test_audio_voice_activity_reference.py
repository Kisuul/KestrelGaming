"""Clocked confirmation, readiness, gaps, and exact duration fixtures."""

from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in ("audio-voice-activity", "audio-event-segmentation", "audio-oscilloscope",
              "audio-pitch-tracking", "audio-tuning-analysis"):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_event_segmentation import FeatureFrame, FeatureGrid
from reference_oscilloscope import ScopeEpoch
from reference_tuning_analysis import TuningSupport
from reference_voice_activity import ActivityRule, ActivityTrack, VoiceActivityDetector, score_durations


RATE = F(16_000)
HOP = 320
ORIGIN = 2**60 + 51
EPOCH = ScopeEpoch("speech trial", ORIGIN, RATE, "capture clock", "mic", "PCM", ("voice",))
GRID = FeatureGrid(EPOCH, HOP, HOP, "synthetic activity score", ("score",))
RULE = ActivityRule(4, 2, 2, 2)
SCORES = (1, 5, 6, 3, 1, 1, 1, 9, 8, 1, 1, 1)


def edge(index):
    return ORIGIN + index * HOP


def frame(index, score, *, grid=GRID, ready=None, delivered=None):
    start = grid.start_sample(index)
    end = start + grid.window_samples
    return FeatureFrame(grid, index, TuningSupport(grid.epoch, start, end, end,
                        ready if ready is not None else end, delivered), None if score is None else (score,))


def series(scores=SCORES, *, grid=GRID):
    return tuple(frame(index, value, grid=grid) for index, value in enumerate(scores))


def speech_intervals(result):
    return result.track.speech_intervals


def times(boundaries):
    return tuple((b.kind, b.sample, b.ready_sample_exclusive) for b in boundaries)


def confusion_ms(score):
    return tuple(F(value) * 1000 / RATE for value in (
        score.true_positive_samples, score.false_positive_samples,
        score.false_negative_samples, score.true_negative_samples,
    ))


def phrase_truth():
    return ActivityTrack(EPOCH, ((edge(0), edge(12)),), ((edge(1), edge(5)),))


class ConfirmationTests(unittest.TestCase):
    def test_reference_spans_boundaries_and_duration_counts(self):
        stream = VoiceActivityDetector(GRID, RULE)
        boundaries = stream.push(series())
        result = stream.finish()
        self.assertEqual(speech_intervals(result), ((edge(1), edge(4)), (edge(7), edge(9))))
        self.assertEqual(times(boundaries), (("onset", edge(1), edge(3)), ("release", edge(4), edge(6)),
                                             ("onset", edge(7), edge(9)), ("release", edge(9), edge(11))))
        first = result.spans[0]
        self.assertEqual(first.end_reason, "release")
        self.assertEqual(first.onset.readiness_delay_samples, 640)
        self.assertEqual(first.release.readiness_delay_samples, 640)
        self.assertEqual(result.track.observed_intervals, ((edge(0), edge(12)),))
        totals = score_durations(result.track, phrase_truth(), (edge(0), edge(12)))
        self.assertEqual(confusion_ms(totals), (60, 40, 20, 120))
        self.assertEqual((totals.miss_rate, totals.false_alarm_rate, totals.f1), (F(1, 4), F(1, 4), F(2, 3)))
        self.assertEqual(totals.excluded_samples, 0)

    def test_callback_splits_preserve_pending_state_and_boundaries(self):
        whole = VoiceActivityDetector(GRID, RULE)
        expected = whole.push(series())
        frames = series()
        split = VoiceActivityDetector(GRID, RULE)
        early = split.push(frames[:2])
        self.assertEqual(early, ())
        self.assertEqual(split.push(()), ())
        middle = split.push(frames[2:10])
        self.assertEqual(times(middle), times(expected[:3]))
        tail = split.push(frames[10:])
        self.assertEqual(early + middle + tail, expected)
        self.assertEqual(split.finish(), whole.finish())

    def test_overlap_moves_readiness_and_preserves_decision_cell_durations(self):
        grid = replace(GRID, window_samples=480)
        detector = VoiceActivityDetector(grid, RULE)
        boundaries = detector.push(series(grid=grid))
        result = detector.finish()
        self.assertEqual(speech_intervals(result), ((edge(1), edge(4)), (edge(7), edge(9))))
        self.assertEqual(result.score_frames[-1].support.end_sample_exclusive, edge(12) + 160)
        self.assertEqual(result.track.observed_intervals, ((edge(0), edge(12)),))
        self.assertEqual(times(boundaries[:2]), (("onset", edge(1), edge(3) + 160),
                                                  ("release", edge(4), edge(6) + 160)))
        totals = score_durations(result.track, phrase_truth(), (edge(0), edge(12)))
        self.assertEqual(confusion_ms(totals), (60, 40, 20, 120))

    def test_prefix_ready_time_includes_delayed_earlier_evidence(self):
        detector = VoiceActivityDetector(GRID, RULE)
        frames = (frame(0, 1, ready=edge(5) + 9, delivered=edge(20)),) + series()[1:]
        events = detector.push(frames)
        self.assertEqual(events[0].sample, edge(1))
        self.assertEqual(events[0].ready_sample_exclusive, edge(5) + 9)
        self.assertEqual(events[1].ready_sample_exclusive, edge(6))
        self.assertEqual(detector.finish().score_frames[0].support.observed_release_sample_exclusive, edge(20))

    def test_threshold_equalities_and_independent_counts(self):
        detector = VoiceActivityDetector(GRID, RULE)
        events = detector.push(series((4, 4, 2, 1, 2, 1, 1)))
        self.assertEqual(times(events), (("onset", edge(0), edge(2)), ("release", edge(5), edge(7))))
        rule = ActivityRule(4, 2, 1, 3)
        detector = VoiceActivityDetector(GRID, rule)
        events = detector.push(series((4, 1, 1, 1)))
        self.assertEqual(times(events), (("onset", edge(0), edge(1)), ("release", edge(1), edge(4))))

    def test_single_noise_burst_does_not_confirm_onset(self):
        detector = VoiceActivityDetector(GRID, RULE)
        detector.push(series((*SCORES[:8], 1, *SCORES[9:])))
        self.assertEqual(speech_intervals(detector.finish()), ((edge(1), edge(4)),))

    def test_end_truncates_open_span_with_pending_release(self):
        detector = VoiceActivityDetector(GRID, RULE)
        events = detector.push(series((4, 4, 1)))
        result = detector.finish()
        self.assertEqual(times(events), (("onset", edge(0), edge(2)),))
        self.assertEqual(speech_intervals(result), ((edge(0), edge(3)),))
        span, = result.spans
        self.assertEqual(span.end_reason, "end_of_observation")
        self.assertIsNone(span.release)
        self.assertIs(detector.finish(), result)
        with self.assertRaisesRegex(ValueError, "ended"):
            detector.push(())
        with self.assertRaisesRegex(ValueError, "ended"):
            detector.gap(1, ready_sample_exclusive=edge(4))


class GapTests(unittest.TestCase):
    def test_gap_during_pending_onset_removes_missing_speech_from_denominator(self):
        detector = VoiceActivityDetector(GRID, RULE)
        self.assertEqual(detector.push(series()[:2]), ())
        detector.gap(1, ready_sample_exclusive=edge(3))
        detector.push(series()[3:])
        result = detector.finish()
        self.assertEqual(speech_intervals(result), ((edge(7), edge(9)),))
        self.assertEqual(result.track.observed_intervals, ((edge(0), edge(2)), (edge(3), edge(12))))
        totals = score_durations(result.track, phrase_truth(), (edge(0), edge(12)))
        self.assertEqual(confusion_ms(totals), (0, 40, 60, 120))
        self.assertEqual(totals.scored_samples, 11 * HOP)
        self.assertEqual(totals.excluded_samples, HOP)
        self.assertEqual(totals.excluded_reference_speech_samples, HOP)

    def test_active_gap_truncates_span_and_delayed_gap_bounds_next_readiness(self):
        detector = VoiceActivityDetector(GRID, RULE)
        detector.push(series()[:3])
        gap = detector.gap(1, ready_sample_exclusive=edge(11) + 17)
        after = detector.push(series()[4:])
        result = detector.finish()
        self.assertEqual(gap.interval, (edge(3), edge(4)))
        self.assertEqual(result.gaps, (gap,))
        self.assertEqual(speech_intervals(result), ((edge(1), edge(3)), (edge(7), edge(9))))
        self.assertEqual(result.spans[0].end_reason, "gap")
        self.assertIsNone(result.spans[0].release)
        self.assertTrue(all(b.ready_sample_exclusive == edge(11) + 17 for b in after))

    def test_gap_clears_pending_release_and_preserves_only_observed_cells(self):
        detector = VoiceActivityDetector(GRID, RULE)
        detector.push(series((4, 4, 1)))
        detector.gap(2, ready_sample_exclusive=edge(5))
        later = (frame(5, 4), frame(6, 4), frame(7, 1), frame(8, 1))
        events = detector.push(later)
        result = detector.finish()
        self.assertEqual(times(events), (("onset", edge(5), edge(7)), ("release", edge(7), edge(9))))
        self.assertEqual(speech_intervals(result), ((edge(0), edge(3)), (edge(5), edge(7))))
        self.assertEqual(result.track.observed_intervals, ((edge(0), edge(3)), (edge(5), edge(9))))

    def test_invalid_batch_and_gap_leave_state_intact(self):
        detector = VoiceActivityDetector(GRID, RULE)
        with self.assertRaisesRegex(ValueError, "consecutive"):
            detector.push((frame(0, 4), frame(2, 4)))
        with self.assertRaisesRegex(ValueError, "record unavailable"):
            detector.push((frame(0, None),))
        detector.push((frame(0, 4),))
        with self.assertRaisesRegex(ValueError, "gap readiness"):
            detector.gap(1, ready_sample_exclusive=ORIGIN)
        events = detector.push((frame(1, 4),))
        self.assertEqual(times(events), (("onset", ORIGIN, edge(2)),))
        self.assertEqual(detector.finish().gaps, ())

    def test_epoch_change_requires_new_observation(self):
        reset_grid = replace(GRID, epoch=replace(EPOCH, epoch_id="after reset"))
        first = VoiceActivityDetector(GRID, RULE)
        first.push((frame(0, 4),))
        with self.assertRaisesRegex(ValueError, "declared feature grid"):
            first.push((frame(1, 4, grid=reset_grid),))
        self.assertEqual(speech_intervals(first.finish()), ())
        second = VoiceActivityDetector(reset_grid, RULE)
        second.push((frame(0, 4, grid=reset_grid),))
        self.assertEqual(speech_intervals(second.finish()), ())


class DurationTests(unittest.TestCase):
    def test_partial_annotations_are_intersected_in_sample_units(self):
        observed = ((edge(0), edge(3)),)
        estimate = ActivityTrack(EPOCH, observed, ((edge(1), edge(2)),))
        reference = ActivityTrack(EPOCH, observed, ((ORIGIN + 160, ORIGIN + 560),))
        result = score_durations(estimate, reference, observed[0])
        self.assertEqual(confusion_ms(result), (15, 5, 10, 30))
        self.assertEqual(result.miss_rate, F(2, 5))
        self.assertEqual(result.false_alarm_rate, F(1, 7))

    def test_reference_and_detector_gaps_both_reduce_scored_time(self):
        def m(value):
            return ORIGIN + 16 * value

        estimate = ActivityTrack(EPOCH, ((m(0), m(20)), (m(30), m(60))), ((m(0), m(20)), (m(30), m(40))))
        reference = ActivityTrack(EPOCH, ((m(0), m(40)), (m(45), m(60))), ((m(10), m(35)),))
        result = score_durations(estimate, reference, (m(0), m(60)))
        self.assertEqual(confusion_ms(result), (15, 15, 0, 15))
        self.assertEqual(result.excluded_samples, 15 * 16)
        self.assertEqual(result.excluded_reference_speech_samples, 10 * 16)
        self.assertEqual(result.common_intervals, ((m(0), m(20)), (m(30), m(40)), (m(45), m(60))))

    def test_zero_denominators_and_observed_nonspeech(self):
        support = ((edge(0), edge(1)),)
        quiet = ActivityTrack(EPOCH, support, ())
        unknown = ActivityTrack(EPOCH, (), ())
        speech = ActivityTrack(EPOCH, support, support)
        no_speech = score_durations(quiet, quiet, support[0])
        self.assertEqual((no_speech.miss_rate, no_speech.false_alarm_rate, no_speech.f1), (None, 0, None))
        self.assertEqual(no_speech.true_negative_samples, HOP)
        no_coverage = score_durations(unknown, speech, support[0])
        self.assertEqual(no_coverage.scored_samples, 0)
        self.assertEqual(no_coverage.excluded_reference_speech_samples, HOP)
        self.assertEqual((no_coverage.miss_rate, no_coverage.false_alarm_rate, no_coverage.f1), (None, None, None))
        missed = score_durations(quiet, speech, support[0])
        self.assertEqual((missed.miss_rate, missed.false_alarm_rate, missed.f1), (1, None, 0))

    def test_evaluation_clips_coverage_and_validates_epoch_and_order(self):
        complete = ActivityTrack(EPOCH, ((edge(0), edge(3)),), ((edge(0), edge(3)),))
        same = score_durations(complete, complete, (ORIGIN + 1, edge(1) + 1))
        self.assertEqual((same.scored_samples, same.true_positive_samples), (HOP, HOP))
        with self.assertRaisesRegex(ValueError, "same sample epoch"):
            score_durations(complete, replace(complete, epoch=replace(EPOCH, tap_id="other tap")), (edge(0), edge(3)))
        with self.assertRaisesRegex(ValueError, "ordered and disjoint"):
            ActivityTrack(EPOCH, ((edge(0), edge(2)), (edge(1), edge(3))), ())
        with self.assertRaisesRegex(ValueError, "within observed"):
            ActivityTrack(EPOCH, ((edge(0), edge(1)),), ((edge(0), edge(2)),))


if __name__ == "__main__":
    unittest.main()
