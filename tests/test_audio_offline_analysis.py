"""Check offline sample support, restart, and record-wide reduction."""

from dataclasses import replace
from fractions import Fraction as F
from itertools import permutations
from math import sqrt
from pathlib import Path
from sys import float_info
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
for skill in (
    "audio-offline-analysis", "audio-reference-validation", "audio-dropout-detection",
    "audio-oscilloscope", "audio-stereo-correlation", "audio-rms-crest-factor",
    "audio-timebase-sync", "audio-spectrogram-waterfall",
):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_dropout_detection import FrameInterval
from reference_offline_analysis import DecodedRecord, FIRPlan, FIRRun, RMSMoments
from reference_oscilloscope import ScopeEpoch
from reference_stft import stft_chunked, stft_frames


X = (0, 0, 1, 0, 0, 0, 0, 2)
H = (1, F(1, 2), F(1, 4))
Y = (0, 0, 1, F(1, 2), F(1, 4), 0, 0, 2, 1, F(1, 2))
EXTENDED = (True, True, False, False, False, False, False, False, True, True)


def source(length=8, origin=0):
    epoch = ScopeEpoch("record clock", origin, F(48_000), "sample clock", "decoded", "FS", ("FC",))
    return DecodedRecord("input digest", "decoder and trim", epoch, "FC",
                         FrameInterval(origin, origin + length))


def fir(record=None, **options):
    return FIRPlan(source() if record is None else record, "FIR configuration", H, **options)


def points(*blocks):
    return tuple((block.support.start_sample + i, value, edge)
                 for block in blocks if block is not None
                 for i, (value, edge) in enumerate(zip(block.values, block.edge_extended)))


def partitioned(plan, samples, cuts):
    runner = FIRRun(plan)
    origin = plan.input_support.start_sample
    blocks = [runner.push(origin + start, samples[start:end]) for start, end in zip(cuts, cuts[1:])]
    return points(*blocks, runner.finish())


class FIRFixtures(unittest.TestCase):
    def test_every_partition_preserves_the_exact_values_and_support(self):
        for origin in (0, 2**60 + 73):
            plan = fir(source(origin=origin), tail="full")
            wanted = tuple((origin + i, value, EXTENDED[i]) for i, value in enumerate(Y))
            for mask in range(2**7):
                cuts = (0,) + tuple(i for i in range(1, 8) if mask & (1 << (i-1))) + (8,)
                with self.subTest(origin=origin, cuts=cuts):
                    self.assertEqual(partitioned(plan, X, cuts), wanted)

    def test_linear_block_accumulation_and_circular_fault(self):
        summed = [F(0)] * 10
        for start, end in ((0, 3), (3, 7), (7, 8)):
            for tick in range(start, end):
                for lag, tap in enumerate(H):
                    summed[tick + lag] += X[tick] * tap
        run = FIRRun(fir(tail="full"))
        self.assertEqual(tuple(value for _, value, _ in points(run.push(0, X), run.finish())), tuple(summed))

        linear = (0, 0, 1, F(1, 2), F(1, 4))
        folded = tuple(sum(linear[i::3]) for i in range(3))
        self.assertEqual(folded, (F(1, 2), F(1, 4), 1))
        self.assertNotEqual(folded, linear[:3])

    def test_prefix_ends_at_input_end(self):
        runner = FIRRun(fir())
        block = runner.push(0, X)
        self.assertEqual((block.support, block.values), (FrameInterval(0, 8), Y[:8]))
        self.assertIsNone(runner.finish())
        self.assertEqual(runner.checkpoint().next_output, 8)

    def test_whole_and_isolated_crops_have_the_same_ticks_and_different_state(self):
        selection = FrameInterval(3, 5)
        whole = FIRRun(fir(output_selection=selection))
        self.assertIsNone(whole.push(0, X[:3]))
        selected = whole.push(3, X[3:])
        self.assertIsNone(whole.finish())
        self.assertEqual((selected.support, selected.values, selected.edge_extended),
                         (selection, (F(1, 2), F(1, 4)), (False, False)))

        local = FIRRun(fir(isolated_input=selection))
        isolated = local.push(3, X[3:5])
        self.assertIsNone(local.finish())
        self.assertEqual((isolated.support, isolated.values, isolated.edge_extended),
                         (selection, (0, 0), (True, True)))

    def test_crop_can_select_only_part_of_the_tail(self):
        selection = FrameInterval(9, 10)
        runner = FIRRun(fir(tail="full", output_selection=selection))
        self.assertIsNone(runner.push(0, X))
        checkpoint = runner.checkpoint()
        self.assertEqual((checkpoint.next_input, checkpoint.next_output), (8, 9))
        restored = FIRRun(checkpoint.plan, checkpoint=checkpoint)
        tail = restored.finish()
        self.assertEqual((tail.support, tail.values, tail.edge_extended),
                         (selection, (F(1, 2),), (True,)))

    def test_unavailable_input_only_affects_nonzero_dependencies(self):
        plan = FIRPlan(source(4), "zero last tap", (1, F(1, 2), 0), tail="full")
        runner = FIRRun(plan)
        prefix = runner.push(0, (1, None, 0, 2))
        tail = runner.finish()
        self.assertEqual(prefix.values + tail.values, (1, None, None, 2, 1, 0))
        self.assertEqual(prefix.edge_extended, (True, False, False, False))
        self.assertEqual(tail.edge_extended, (True, True))

    def test_single_tap_has_no_history_or_tail(self):
        plan = FIRPlan(source(2), "one tap", (2,), tail="full")
        runner = FIRRun(plan)
        first = runner.push(0, (3,))
        self.assertEqual(runner.checkpoint().history, ())
        last = runner.push(1, (4,))
        self.assertEqual(points(first, last, runner.finish()), ((0, 6, False), (1, 8, False)))

    def test_record_shorter_than_history_keeps_both_edges(self):
        plan = FIRPlan(source(1, 9), "longer filter", H, tail="full")
        runner = FIRRun(plan)
        self.assertEqual(points(runner.push(9, (4,)), runner.finish()),
                         ((9, 4, True), (10, 2, True), (11, 1, True)))

    def test_forward_backward_impulse_has_pre_response(self):
        plan = FIRPlan(source(32), "impulse control", (1, F(1, 2)))
        impulse = (0,)*10 + (1,) + (0,)*21
        forward_run = FIRRun(plan)
        forward = forward_run.push(0, impulse).values
        self.assertIsNone(forward_run.finish())
        self.assertEqual(tuple((i, value) for i, value in enumerate(forward) if value),
                         ((10, 1), (11, F(1, 2))))

        reversed_record = replace(plan.record, input_id="reversed pass")
        reverse_run = FIRRun(replace(plan, record=reversed_record))
        result = reverse_run.push(0, forward[::-1]).values[::-1]
        self.assertIsNone(reverse_run.finish())
        self.assertEqual(tuple((i, value) for i, value in enumerate(result) if value),
                         ((9, F(1, 2)), (10, F(5, 4)), (11, F(1, 2))))

    def test_reject_invalid_plan_and_sample_metadata(self):
        record = source()
        for settings in (
            {"taps": ()}, {"taps": (1, True)}, {"taps": (float("nan"),)},
            {"tail": "undefined"}, {"isolated_input": FrameInterval(7, 9)},
            {"output_selection": FrameInterval(7, 9)},
        ):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                replace(fir(record), **settings)
        with self.assertRaisesRegex(ValueError, "channel"):
            replace(record, channel_id="missing")

    def test_invalid_offers_and_early_finish_do_not_change_state(self):
        runner = FIRRun(fir(tail="full"))
        runner.push(0, X[:3])
        saved = runner.checkpoint()
        for start, chunk in ((2, (0,)), (4, (0,)), (3, ()), (3, X), (3, (float("inf"),))):
            with self.subTest(start=start, chunk=chunk), self.assertRaises(ValueError):
                runner.push(start, chunk)
            self.assertEqual(runner.checkpoint(), saved)
        with self.assertRaisesRegex(ValueError, "complete"):
            runner.finish()
        self.assertEqual(runner.checkpoint(), saved)


class RestartFixtures(unittest.TestCase):
    def test_resume_at_each_input_cut_matches_continuous_output(self):
        origin = 2**60 + 73
        plan = fir(source(origin=origin), tail="full")
        wanted = tuple((origin + i, sample, EXTENDED[i]) for i, sample in enumerate(Y))
        for cut in range(len(X) + 1):
            with self.subTest(cut=cut):
                first = FIRRun(plan)
                prefix = first.push(origin, X[:cut]) if cut else None
                saved = first.checkpoint()
                self.assertEqual(saved.history, X[max(0, cut-2):cut])
                self.assertEqual((saved.next_input, saved.next_output), (origin+cut, origin+cut))

                resumed = FIRRun(plan, checkpoint=saved)
                rest = resumed.push(origin + cut, X[cut:]) if cut < len(X) else None
                self.assertEqual(points(prefix, rest, resumed.finish()), wanted)

    def test_input_end_is_distinct_from_tail_commit(self):
        plan = fir(tail="full")
        first = FIRRun(plan)
        first.push(0, X)
        before = first.checkpoint()
        self.assertEqual((before.next_input, before.next_output, before.finished), (8, 8, False))
        resumed = FIRRun(plan, checkpoint=before)
        tail = resumed.finish()
        self.assertEqual((tail.support, tail.values), (FrameInterval(8, 10), (1, F(1, 2))))
        after = resumed.checkpoint()
        self.assertEqual((after.next_input, after.next_output, after.finished), (8, 10, True))
        self.assertIsNone(resumed.finish())
        finished = FIRRun(plan, checkpoint=after)
        self.assertIsNone(finished.finish())
        with self.assertRaisesRegex(ValueError, "finished"):
            finished.push(8, (0,))
        self.assertEqual(finished.checkpoint(), after)

    def test_nonzero_absolute_input_and_output_frontiers_survive_selection(self):
        plan = fir(isolated_input=FrameInterval(2, 7), output_selection=FrameInterval(4, 6), tail="full")
        first = FIRRun(plan)
        self.assertIsNone(first.push(2, X[2:4]))
        saved = first.checkpoint()
        self.assertEqual((saved.next_input, saved.next_output), (4, 4))
        restored = FIRRun(plan, checkpoint=saved)
        block = restored.push(4, X[4:7])
        self.assertEqual((block.support, block.values), (FrameInterval(4, 6), (F(1, 4), 0)))
        self.assertEqual((restored.checkpoint().next_input, restored.checkpoint().next_output), (7, 6))
        self.assertIsNone(restored.finish())

    def test_reject_changed_source_and_configuration(self):
        plan = fir(tail="full")
        first = FIRRun(plan)
        first.push(0, X[:3])
        saved = first.checkpoint()
        for different in (
            replace(plan, record=replace(plan.record, input_id="different input")),
            replace(plan, record=replace(plan.record, decoder_id="different decoder")),
            replace(plan, configuration_id="different analysis"),
            replace(plan, taps=(1, 0, 0)), replace(plan, tail="prefix"),
            replace(plan, output_selection=FrameInterval(3, 5)),
        ):
            with self.subTest(plan=different), self.assertRaisesRegex(ValueError, "match"):
                FIRRun(different, checkpoint=saved)

    def test_reject_inconsistent_checkpoint_frontiers_and_history(self):
        plan = fir(tail="full")
        first = FIRRun(plan)
        first.push(0, X[:3])
        saved = first.checkpoint()
        for fields in (
            {"next_input": -1}, {"next_input": True}, {"next_input": 9},
            {"next_output": 4}, {"finished": True},
            {"history": (1,)}, {"history": (float("nan"), 1)},
        ):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                FIRRun(plan, checkpoint=replace(saved, **fields))
        self.assertEqual(first.checkpoint(), saved)


class FrameFixture(unittest.TestCase):
    def test_stft_frames_keep_the_record_grid_across_chunks(self):
        origin = 2**60 + 73
        window = [1.0] * 4
        whole = stft_frames(list(X), window, 48_000, 2, origin_sample=origin)
        chunked = stft_chunked([list(X[:3]), list(X[3:7]), list(X[7:])], window, 48_000, 2,
                               origin_sample=origin)
        self.assertEqual(whole, chunked)
        frames = whole["frames"]
        self.assertEqual(tuple(f["start_sample"] - origin for f in frames), (0, 2, 4))
        self.assertEqual(tuple(f["end_sample_exclusive"] - origin for f in frames), (4, 6, 8))
        self.assertEqual(tuple(f["center_sample_twice"] - 2*origin for f in frames), (3, 7, 11))


class RMSFixtures(unittest.TestCase):
    def test_pool_squared_sums_before_square_root(self):
        record = source(10)
        first = RMSMoments.measure(record, FrameInterval(0, 1), (1,))
        last = RMSMoments.measure(record, FrameInterval(1, 10), (0,) * 9)
        pooled = first.merge(last)
        self.assertEqual((pooled.sum_squares, pooled.valid_count, pooled.mean_square), (1, 10, F(1, 10)))
        self.assertEqual(pooled.rms, sqrt(0.1))
        self.assertEqual((first.rms + last.rms) / 2, 0.5)

    def test_pool_disjoint_evidence_in_any_order(self):
        record = source(8)
        blocks = (
            RMSMoments.measure(record, FrameInterval(0, 2), (1, None)),
            RMSMoments.measure(record, FrameInterval(3, 5), (0, F(-1, 2))),
            RMSMoments.measure(record, FrameInterval(7, 8), (2,)),
        )
        reference = blocks[0].merge(blocks[1]).merge(blocks[2])
        for a, b, c in permutations(blocks):
            self.assertEqual(a.merge(b.merge(c)), reference)
        self.assertEqual((reference.sum_squares, reference.valid_count), (F(21, 4), 4))
        self.assertEqual(reference.spans, (FrameInterval(0, 2), FrameInterval(3, 5), FrameInterval(7, 8)))

    def test_missing_samples_have_no_count_and_zero_samples_do(self):
        record = source(3)
        partial = RMSMoments.measure(record, record.support, (1, None, 0))
        self.assertEqual((partial.valid_count, partial.mean_square, partial.rms), (2, F(1, 2), sqrt(0.5)))
        empty = RMSMoments.measure(record, record.support, (None, None, None))
        self.assertEqual((empty.sum_squares, empty.valid_count, empty.mean_square, empty.rms), (0, 0, None, None))
        zeros = RMSMoments.measure(record, record.support, (0, 0, 0))
        self.assertEqual((zeros.valid_count, zeros.mean_square, zeros.rms), (3, 0, 0.0))

    def test_reject_overlaps_and_mismatched_records(self):
        record = source()
        first = RMSMoments.measure(record, FrameInterval(0, 2), (0, 1))
        overlap = RMSMoments.measure(record, FrameInterval(1, 3), (1, 0))
        different = RMSMoments.measure(replace(record, input_id="other"), FrameInterval(2, 3), (0,))
        for other in (first, overlap, different):
            with self.subTest(other=other), self.assertRaises(ValueError):
                first.merge(other)
        self.assertEqual((first.valid_count, first.sum_squares), (2, 1))

    def test_square_root_recovers_extreme_representable_rms(self):
        record = source(1)
        for value in (2.0**-1074, float_info.max):
            with self.subTest(value=value):
                result = RMSMoments.measure(record, record.support, (value,))
                self.assertEqual(result.mean_square, F(value)**2)
                self.assertEqual(result.rms, value)

    def test_out_of_range_rms_keeps_exact_moments(self):
        record = source(1)
        result = RMSMoments.measure(record, record.support, (2**1024,))
        self.assertEqual(result.mean_square, 2**2048)
        with self.assertRaisesRegex(OverflowError, "binary64"):
            _ = result.rms

    def test_reject_bad_block_length_and_invalid_samples(self):
        record = source(2)
        for samples in ((1,), (float("nan"), 1), (True, None)):
            with self.subTest(samples=samples), self.assertRaises(ValueError):
                RMSMoments.measure(record, record.support, samples)
