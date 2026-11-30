"""Check callback timestamp arithmetic and analysis handoff ownership."""

from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
for skill in (
    "audio-realtime-integration", "audio-reference-validation", "audio-dropout-detection",
    "audio-oscilloscope", "audio-rms-crest-factor", "audio-timebase-sync",
):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_dropout_detection import FrameInterval
from reference_oscilloscope import ScopeEpoch
from reference_realtime_integration import AnalysisHandoff, AnalysisRecord, CallbackTiming


RATE = 48_000
SOURCE = ScopeEpoch("first", 0, F(RATE), "device clock", "callback input", "FS", ("FL", "FR"))


def milliseconds(value):
    return F(value) / 1000


def timed(frames, start, finish, deadline=None, *, release=None, origin=0):
    return CallbackTiming(
        frames, RATE, "host schedule",
        origin + milliseconds(start), origin + milliseconds(finish),
        None if deadline is None else origin + milliseconds(deadline),
        None if release is None else origin + milliseconds(release),
    )


def handoff(epoch=SOURCE, capacity=2):
    return AnalysisHandoff(epoch, capacity_records=capacity, max_block_frames=96)


def record(start, end, *, epoch=SOURCE, validity="observed"):
    return AnalysisRecord(epoch, FrameInterval(epoch.origin_sample + start, epoch.origin_sample + end), validity)


def consume(queue):
    result = queue.claim()
    if result is not None:
        queue.release(result)
    return result


class TimingFixtures(unittest.TestCase):
    def test_nominal_durations_across_callback_sizes(self):
        results = [timed(n, 0, 0).nominal_seconds for n in (64, 128, 256)]
        self.assertEqual(results, [F(1, 750), F(1, 375), F(2, 375)])

    def test_nominal_period_uses_the_supplied_rate(self):
        result = CallbackTiming(100, F(48_000_000, 1001), "host schedule", 0, 0)
        self.assertEqual(result.nominal_seconds, F(1001, 480_000))

    def test_mean_cost_hides_the_last_miss(self):
        period = F(4, 3)
        blocks = []
        for index, cost in enumerate((F(9, 10), F(9, 10), F(9, 5))):
            release = index * period
            blocks.append(timed(64, release, release + cost, release + period, release=release))
        self.assertEqual(sum(b.duration_seconds for b in blocks) / 3, milliseconds(F(6, 5)))
        self.assertEqual(tuple(b.missed_deadline for b in blocks), (False, False, True))
        self.assertEqual(blocks[-1].margin_seconds, milliseconds(F(-7, 15)))

    def test_dispatch_delay_changes_the_margin(self):
        late = timed(64, F(1, 2), F(7, 5), F(4, 3), release=0)
        self.assertEqual(late.duration_seconds, milliseconds(F(9, 10)))
        self.assertEqual(late.start_delay_seconds, milliseconds(F(1, 2)))
        self.assertEqual(late.margin_seconds, milliseconds(F(-1, 15)))
        self.assertTrue(late.missed_deadline)

    def test_supplied_host_deadline_controls_the_result(self):
        nominal = timed(128, 0, F(9, 5), F(8, 3))
        actual = timed(128, 0, F(9, 5), F(3, 2))
        self.assertEqual(nominal.margin_seconds, milliseconds(F(13, 15)))
        self.assertFalse(nominal.missed_deadline)
        self.assertEqual(actual.margin_seconds, milliseconds(F(-3, 10)))
        self.assertTrue(actual.missed_deadline)

    def test_exact_deadline_and_unknown_deadline_are_distinct(self):
        at_deadline = timed(64, 0, F(4, 3), F(4, 3))
        unknown = timed(64, 0, F(4, 3))
        self.assertEqual(at_deadline.margin_seconds, 0)
        self.assertFalse(at_deadline.missed_deadline)
        self.assertEqual(unknown.duration_seconds, F(1, 750))
        self.assertIsNone(unknown.margin_seconds)
        self.assertIsNone(unknown.missed_deadline)
        self.assertIsNone(unknown.start_delay_seconds)

    def test_same_timing_at_a_large_clock_origin(self):
        late_start = (64, F(1, 2), F(7, 5), F(4, 3))
        regular = timed(*late_start, release=0)
        shifted = timed(*late_start, release=0, origin=2**60)
        self.assertEqual(float(shifted.start_seconds), float(shifted.finish_seconds))
        self.assertEqual(shifted.duration_seconds, regular.duration_seconds)
        self.assertEqual(shifted.start_delay_seconds, regular.start_delay_seconds)
        self.assertEqual(shifted.margin_seconds, regular.margin_seconds)

    def test_a_deadline_can_be_past_when_the_callback_starts(self):
        result = timed(64, 2, F(9, 4), 1, release=F(3, 2))
        self.assertTrue(result.missed_deadline)
        self.assertEqual(result.margin_seconds, milliseconds(F(-5, 4)))

    def test_reject_invalid_timing_metadata(self):
        fixture = timed(64, 0, 1, 2, release=0)
        for fields in (
            {"frames": 0}, {"frames": True}, {"rate_hz": 0}, {"rate_hz": float("inf")},
            {"clock_domain": " "}, {"start_seconds": None}, {"finish_seconds": float("nan")},
            {"deadline_seconds": float("-inf")}, {"finish_seconds": -1}, {"release_seconds": 1},
        ):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                replace(fixture, **fields)


class HandoffFixtures(unittest.TestCase):
    def test_variable_block_schedule_tracks_source_time_through_a_drop(self):
        for origin in (0, 2**60 + 72):
            with self.subTest(origin=origin):
                epoch = replace(SOURCE, origin_sample=origin)
                queue = handoff(epoch)
                offered = tuple(record(a, b, epoch=epoch)
                                for a, b in ((0, 96), (96, 144), (144, 240), (240, 288), (288, 336)))
                first, second, dropped, fourth, final = offered
                self.assertEqual(tuple(queue.offer(b) for b in offered[:3]), (True, True, False))
                self.assertEqual(queue.observed_end, origin + 240)
                self.assertEqual(queue.occupied_records, 2)
                self.assertIs(consume(queue), first)
                self.assertTrue(queue.offer(fourth))
                self.assertEqual((consume(queue), consume(queue)), (second, fourth))
                self.assertTrue(queue.offer(final))
                self.assertIs(consume(queue), final)
                terminal = queue.stop()
                coverage = queue.finish()
                self.assertEqual((terminal.dropped_records, terminal.dropped_frames), (1, 96))
                self.assertEqual(terminal.end_sample_exclusive, origin + 336)
                self.assertEqual(coverage.terminal, terminal)
                self.assertEqual(coverage.gaps, (dropped.support,))
                self.assertEqual((coverage.delivered_frames, coverage.fraction), (240, F(5, 7)))

    def test_held_slot_remains_occupied_until_release(self):
        queue = handoff()
        first, second = record(0, 96), record(96, 144)
        self.assertTrue(queue.offer(first))
        self.assertTrue(queue.offer(second))
        claim = queue.claim()
        self.assertIs(claim, first)
        self.assertEqual(queue.occupied_records, 2)
        self.assertFalse(queue.offer(record(144, 192)))
        self.assertEqual(queue.occupied_records, 2)
        queue.release(claim)
        self.assertEqual(queue.occupied_records, 1)
        final = record(192, 240)
        self.assertTrue(queue.offer(final))
        self.assertEqual((consume(queue), consume(queue)), (second, final))
        queue.stop()
        coverage = queue.finish()
        self.assertEqual(coverage.gaps, (FrameInterval(144, 192),))
        self.assertEqual((coverage.delivered_frames, coverage.fraction), (192, F(4, 5)))

    def test_terminal_drop_stays_visible_after_drain(self):
        queue = handoff()
        for first, end in ((0, 96), (96, 144), (144, 240)):
            queue.offer(record(first, end))
        terminal = queue.stop()
        self.assertEqual(terminal.end_sample_exclusive, 240)
        self.assertEqual((terminal.dropped_records, terminal.dropped_frames), (1, 96))
        with self.assertRaisesRegex(ValueError, "drain"):
            queue.finish()
        first = consume(queue)
        held = queue.claim()
        with self.assertRaisesRegex(ValueError, "drain"):
            queue.finish()
        queue.release(held)
        self.assertIs(queue.stop(), terminal)
        self.assertEqual((first.support, held.support), (FrameInterval(0, 96), FrameInterval(96, 144)))
        report = queue.finish()
        self.assertEqual(report.gaps, (FrameInterval(144, 240),))
        self.assertEqual((report.delivered_frames, report.fraction), (144, F(3, 5)))
        self.assertEqual(queue.finish(), report)

    def test_adjacent_tail_drops_make_one_gap_with_two_dropped_records(self):
        queue = handoff()
        spans = ((0, 96), (96, 144), (144, 192), (192, 208))
        self.assertEqual(tuple(queue.offer(record(a, b)) for a, b in spans), (True, True, False, False))
        terminal = queue.stop()
        consume(queue)
        consume(queue)
        report = queue.finish()
        self.assertEqual((terminal.dropped_records, terminal.dropped_frames), (2, 64))
        self.assertEqual(report.gaps, (FrameInterval(144, 208),))
        self.assertEqual(report.fraction, F(9, 13))

    def test_middle_and_terminal_gaps_stay_separate(self):
        queue = handoff(capacity=1)
        self.assertTrue(queue.offer(record(0, 32)))
        self.assertFalse(queue.offer(record(32, 64)))
        consume(queue)
        self.assertTrue(queue.offer(record(64, 80)))
        self.assertFalse(queue.offer(record(80, 96)))
        queue.stop()
        consume(queue)
        report = queue.finish()
        self.assertEqual(report.gaps, (FrameInterval(32, 64), FrameInterval(80, 96)))
        self.assertEqual(report.fraction, F(1, 2))

    def test_new_epoch_retains_independent_coordinates_and_coverage(self):
        old = handoff(capacity=1)
        self.assertTrue(old.offer(record(0, 48)))
        self.assertFalse(old.offer(record(48, 96)))
        old.stop()
        consume(old)
        prior = old.finish()
        epoch = replace(SOURCE, epoch_id="restarted", rate_hz=F(44_100), channel_ids=("FC",))
        new = handoff(epoch)
        with self.assertRaisesRegex(ValueError, "current epoch"):
            new.offer(record(0, 48))
        self.assertTrue(new.offer(record(0, 48, epoch=epoch)))
        self.assertEqual(consume(new).epoch, epoch)
        self.assertEqual(new.stop().end_sample_exclusive, 48)
        self.assertEqual(new.finish().fraction, 1)
        self.assertEqual(new.finish().gaps, ())
        self.assertEqual(prior.gaps, (FrameInterval(48, 96),))
        self.assertEqual(old.finish(), prior)

    def test_delivery_coverage_keeps_record_validity(self):
        queue = handoff()
        synthetic = record(0, 16, validity="synthetic")
        unknown = record(16, 64, validity="unknown")
        self.assertTrue(queue.offer(synthetic))
        self.assertTrue(queue.offer(unknown))
        self.assertEqual((consume(queue).validity, consume(queue).validity), ("synthetic", "unknown"))
        queue.stop()
        self.assertEqual(queue.finish().fraction, 1)

    def test_premature_finish_and_stale_release_leave_the_claim_intact(self):
        queue = handoff()
        with self.assertRaisesRegex(ValueError, "stop"):
            queue.finish()
        first = record(0, 48)
        self.assertTrue(queue.offer(first))
        self.assertIs(queue.claim(), first)
        with self.assertRaisesRegex(ValueError, "another read"):
            queue.claim()
        with self.assertRaisesRegex(ValueError, "current claim"):
            queue.release(record(0, 48))
        self.assertEqual(queue.occupied_records, 1)
        queue.release(first)
        with self.assertRaisesRegex(ValueError, "current claim"):
            queue.release(first)
        self.assertIsNone(queue.claim())

    def test_invalid_offers_leave_occupied_records_and_cursor_intact(self):
        queue = handoff(capacity=1)
        first = record(0, 48)
        self.assertTrue(queue.offer(first))
        for invalid in (record(49, 97), record(0, 48), record(48, 145)):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                queue.offer(invalid)
            self.assertEqual((queue.observed_end, queue.occupied_records), (48, 1))
        self.assertIs(consume(queue), first)
        terminal = queue.stop()
        self.assertEqual((terminal.dropped_records, terminal.dropped_frames), (0, 0))
        self.assertEqual(queue.finish().fraction, 1)

    def test_stop_blocks_new_offers_and_empty_coverage_is_unavailable(self):
        origin = 2**60 + 72
        epoch = replace(SOURCE, origin_sample=origin)
        queue = handoff(epoch)
        self.assertEqual(queue.stop().end_sample_exclusive, origin)
        with self.assertRaisesRegex(ValueError, "stopped"):
            queue.offer(record(0, 48, epoch=epoch))
        self.assertIsNone(queue.claim())
        report = queue.finish()
        self.assertEqual((report.delivered_frames, report.gaps), (0, ()))
        self.assertIsNone(report.fraction)

    def test_reject_invalid_capacity_and_record_metadata(self):
        for slots, limit in ((0, 96), (True, 96), (1, 0), (1, 1.5)):
            with self.subTest(slots=slots, limit=limit), self.assertRaises(ValueError):
                AnalysisHandoff(SOURCE, capacity_records=slots, max_block_frames=limit)
        with self.assertRaisesRegex(ValueError, "origin"):
            AnalysisRecord(replace(SOURCE, origin_sample=5), FrameInterval(0, 4))
        with self.assertRaisesRegex(ValueError, "validity"):
            record(0, 1, validity="unclassified")
