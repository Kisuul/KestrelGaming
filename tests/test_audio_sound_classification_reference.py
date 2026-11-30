"""Clip assignment, label support, threshold metrics, and tied ranking fixtures."""

from dataclasses import replace
from fractions import Fraction as F
from itertools import permutations
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in ("audio-sound-classification", "audio-pitch-tracking", "audio-oscilloscope"):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_sound_classification import (
    ClassObservation, ClassRule, ClipAssignment, ClipObservation, ConfusionCounts,
    EvaluationProfile, MissingMembership, SplitConflict, audit_split, evaluate_clips,
)


FIXTURE = (
    (1, 0, ".9", ".1"),
    (0, 1, ".8", ".9"),
    (1, 1, ".7", ".4"),
    (0, 0, ".6", ".2"),
    (0, 0, ".2", ".3"),
    (0, 1, ".1", ".5"),
)


def assignment(clip, partition, *sources, memberships=()):
    return ClipAssignment(clip, partition, sources, memberships)


def profile(rules=(("A", ".5"), ("B", ".5"))):
    return EvaluationProfile("declared classes", "clip presence review", "fixed model", "fixed input pipeline",
                             "larger means more present", tuple(ClassRule(label, F(score)) for label, score in rules))


def cell(class_id, label, score):
    state = {0: "absent", 1: "present"}.get(label, label)
    return ClassObservation(class_id, state, None if score is None else F(score))


def six_clips():
    return tuple(ClipObservation(f"clip-{i}", (cell("A", a, x), cell("B", b, y)))
                 for i, (a, b, x, y) in enumerate(FIXTURE, start=1))


def one_class_rows(pairs):
    return tuple(ClipObservation(str(i), (cell("A", label, score),))
                 for i, (label, score) in enumerate(pairs))


def clean_audit(rows):
    return audit_split((assignment("train-clip", "train", "training-source"),
                        assignment("validation-clip", "validation", "validation-source"),
                        *(assignment(row.clip_id, "test", f"source-{row.clip_id}") for row in rows)))


def score(rows, spec=None):
    return evaluate_clips(profile() if spec is None else spec, clean_audit(rows), "test", rows)


class SplitTests(unittest.TestCase):
    def test_unique_clips_can_share_an_original_across_partitions(self):
        splits = (
            assignment("train-1", "train", "take-2"), assignment("train-2", "train", "take-7"),
            assignment("test-1", "test", "take-7"), assignment("test-2", "test", "take-13"),
        )
        result = audit_split(splits)
        self.assertFalse(result.qualified)
        self.assertEqual(result.conflicts, (
            SplitConflict("source", "take-7", (("test", ("test-1",)), ("train", ("train-2",)))),
        ))
        self.assertEqual(result.missing_memberships, ())
        with self.assertRaisesRegex(ValueError, "qualified"):
            evaluate_clips(profile(), result, "test", ())

    def test_check_speaker_and_room_keys_independently(self):
        splits = (
            assignment("train-1", "train", "take-2", memberships=(("speaker", "s1"), ("room", "r1"))),
            assignment("validate-1", "validation", "take-20", memberships=(("speaker", "s1"), ("room", "r2"))),
            assignment("test-1", "test", "take-13", memberships=(("speaker", "s3"), ("room", "r2"))),
        )
        result = audit_split(splits, group_keys=("speaker", "room"))
        self.assertFalse(result.qualified)
        self.assertEqual(result.conflicts, (
            SplitConflict("room", "r2", (("test", ("test-1",)), ("validation", ("validate-1",)))),
            SplitConflict("speaker", "s1", (("train", ("train-1",)), ("validation", ("validate-1",)))),
        ))
        self.assertTrue(audit_split(splits).qualified)

    def test_mixed_clips_keep_all_originals_and_group_members(self):
        splits = (
            assignment("training", "train", "take-7", memberships=(("speaker", "s2"),)),
            assignment("test-mix", "test", "take-8", "take-7", memberships=(("speaker", "s1"), ("speaker", "s2"))),
        )
        result = audit_split(splits, group_keys=("speaker",))
        self.assertEqual(tuple((edge.key, edge.group_id) for edge in result.conflicts),
                         (("source", "take-7"), ("speaker", "s2")))
        self.assertFalse(result.qualified)

    def test_missing_required_membership_is_visible_and_holds_scoring(self):
        result = audit_split((
            assignment("train", "train", "first", memberships=(("speaker", "s1"),)),
            assignment("test", "test", "second"),
        ), group_keys=("speaker",))
        self.assertEqual(result.conflicts, ())
        self.assertEqual(result.missing_memberships, (MissingMembership("test", "test", "speaker"),))
        self.assertFalse(result.qualified)
        with self.assertRaisesRegex(ValueError, "qualified"):
            evaluate_clips(profile(), result, "test", ())

    def test_crops_can_share_a_source_within_one_partition(self):
        splits = (
            assignment("train", "train", "take-A"),
            assignment("crop-a", "test", "take-B", memberships=(("speaker", "s1"),)),
            assignment("crop-b", "test", "take-B", memberships=(("speaker", "s1"),)),
        )
        result = audit_split(splits)
        self.assertTrue(result.qualified)
        self.assertEqual(result.conflicts, ())
        self.assertEqual(result.manifest, splits)

    def test_reject_duplicate_clips_and_invalid_group_metadata(self):
        for invalid in (
            lambda: audit_split((assignment("dup", "train", "a"), assignment("dup", "test", "b"))),
            lambda: audit_split((), group_keys=("speaker", "speaker")),
            lambda: audit_split((), group_keys=("source",)),
            lambda: assignment("clip", "test"),
            lambda: assignment("clip", "test", "same", "same"),
            lambda: assignment("clip", "test", "a", memberships=(("speaker", "s"), ("speaker", "s"))),
            lambda: assignment("clip", "test", "a", memberships=(("speaker", ""),)),
            lambda: assignment("clip", "test", "a", memberships=(("source", "b"),)),
        ):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    invalid()


class MetricTests(unittest.TestCase):
    def test_six_clip_threshold_counts_and_aggregates(self):
        rows = six_clips()
        result = score(rows)
        a, b = result.classes
        self.assertEqual(a.counts, ConfusionCounts(2, 2, 0, 2))
        self.assertEqual(b.counts, ConfusionCounts(2, 0, 1, 3))
        self.assertEqual((a.counts.precision, a.counts.recall), (F(1, 2), 1))
        self.assertEqual((b.counts.positive_support, b.counts.negative_support), (3, 3))
        self.assertEqual((a.average_precision, b.average_precision), (F(5, 6), 1))
        self.assertEqual(result.pooled_counts, ConfusionCounts(4, 2, 1, 5))
        self.assertEqual(result.micro_f1, F(8, 11))
        self.assertEqual(result.macro_f1, F(11, 15))
        self.assertEqual(result.mean_average_precision, F(11, 12))
        self.assertEqual(result.macro_f1_classes, ("A", "B"))
        self.assertEqual(result.mean_ap_classes, ("A", "B"))
        self.assertEqual(result.observations, rows)
        self.assertEqual(result.profile.annotation_policy_id, "clip presence review")

    def test_use_per_class_thresholds_and_align_by_class_id(self):
        rows = tuple(replace(clip, classes=clip.classes[::-1]) for clip in six_clips())
        result = score(rows, profile((("A", ".8"), ("B", ".4"))))
        a, b = result.classes
        self.assertEqual(a.counts, ConfusionCounts(1, 1, 1, 3))
        self.assertEqual(b.counts, ConfusionCounts(3, 0, 0, 3))
        self.assertEqual((a.average_precision, b.average_precision), (F(5, 6), 1))

    def test_group_ties_regardless_of_input_order(self):
        rows = one_class_rows(((1, ".9"), (0, ".8"), (1, ".8"), (0, ".7"), (1, ".2")))
        spec = profile((("A", ".5"),))
        audit = clean_audit(rows)
        for ordering in permutations(rows):
            result, = evaluate_clips(spec, audit, "test", ordering).classes
            self.assertEqual(result.average_precision, F(34, 45))
            self.assertEqual(tuple(point.threshold for point in result.ranking),
                             (F(".9"), F(".8"), F(".7"), F(".2")))
            self.assertEqual(result.ranking[1].counts, ConfusionCounts(2, 1, 1, 1))

    def test_exact_scores_can_be_distinct_below_float_resolution(self):
        lower = F(1, 2)
        upper = lower + F(1, 10**60)
        rows = one_class_rows(((0, lower), (1, upper)))
        result, = score(rows, profile((("A", upper),))).classes
        self.assertEqual(result.counts, ConfusionCounts(1, 0, 0, 1))
        self.assertEqual(tuple(point.threshold for point in result.ranking), (upper, lower))
        self.assertEqual(result.average_precision, 1)

    def test_eligibility_is_per_class_on_the_same_clip(self):
        masked = ClipObservation("partial", (cell("A", "unknown", ".99"), cell("B", 0, ".75")))
        a, b = score((*six_clips(), masked)).classes
        self.assertEqual(a.counts, ConfusionCounts(2, 2, 0, 2))
        self.assertEqual((a.unknown_count, a.unreviewed_count, a.average_precision), (1, 0, F(5, 6)))
        self.assertEqual(b.counts, ConfusionCounts(2, 1, 1, 3))
        self.assertEqual((b.unknown_count, b.unreviewed_count, b.average_precision), (0, 0, F(29, 36)))

    def test_keep_unknown_and_unreviewed_counts_when_no_cells_are_eligible(self):
        rows = one_class_rows((("unknown", "1"), ("unreviewed", None)))
        result = score(rows, profile((("A", ".5"),)))
        item, = result.classes
        self.assertEqual((item.unknown_count, item.unreviewed_count), (1, 1))
        self.assertEqual(item.counts, ConfusionCounts(0, 0, 0, 0))
        self.assertEqual(item.ranking, ())
        self.assertIsNone(result.micro_f1)
        self.assertIsNone(result.macro_f1)
        self.assertIsNone(result.mean_average_precision)

    def test_zero_positive_support_and_zero_f1_have_distinct_mean_policies(self):
        rows = (
            ClipObservation("1", (cell("A", 1, ".8"), cell("B", 0, ".8"), cell("C", 0, ".1"))),
            ClipObservation("2", (cell("A", 0, ".1"), cell("B", 0, ".1"), cell("C", 0, ".2"))),
        )
        result = score(rows, profile((("A", ".5"), ("B", ".5"), ("C", ".5"))))
        a, b, c = result.classes
        self.assertEqual(a.counts.f1, 1)
        self.assertEqual(b.counts.f1, 0)
        self.assertIsNone(c.counts.f1)
        self.assertIsNone(b.average_precision)
        self.assertIsNone(c.average_precision)
        self.assertEqual(result.micro_f1, F(2, 3))
        self.assertEqual(result.macro_f1, F(1, 2))
        self.assertEqual(result.mean_average_precision, 1)
        self.assertEqual(result.macro_f1_classes, ("A", "B"))
        self.assertEqual(result.mean_ap_classes, ("A",))
        self.assertEqual(c.counts.true_negatives, 2)

    def test_finite_scores_can_use_a_logit_scale(self):
        rows = one_class_rows(((1, 2), (0, -3)))
        spec = replace(profile((("A", "0"),)), score_scale="logit")
        result, = score(rows, spec).classes
        self.assertEqual(result.counts, ConfusionCounts(1, 0, 0, 1))
        self.assertEqual(result.average_precision, 1)

    def test_reject_an_omitted_duplicate_or_foreign_clip(self):
        rows = six_clips()
        audit = clean_audit(rows)
        foreign = replace(rows[-1], clip_id="train-clip")
        for observations in (rows[:-1], rows[:-1] + (foreign,), rows + (rows[0],)):
            with self.subTest(observations=observations):
                with self.assertRaisesRegex(ValueError, "roster"):
                    evaluate_clips(profile(), audit, "test", observations)
        with self.assertRaisesRegex(ValueError, "roster"):
            evaluate_clips(profile(), audit, "unknown split", ())

    def test_require_explicit_annotation_cells_and_eligible_scores(self):
        rows = six_clips()
        wrong_class = replace(rows[0].classes[0], class_id="C")
        for classes in (rows[0].classes[1:], (wrong_class, rows[0].classes[1])):
            with self.subTest(classes=classes):
                wrong = (replace(rows[0], classes=classes), *rows[1:])
                with self.assertRaisesRegex(ValueError, "every class"):
                    score(wrong)
        for invalid in (
            lambda: ClassObservation("A", "present", None),
            lambda: ClassObservation("A", "absent", None),
            lambda: ClassObservation("A", "unknown", float("nan")),
            lambda: ClassObservation("A", "unlabelled", 0),
            lambda: ClipObservation("clip", (rows[0].classes[0], rows[0].classes[0])),
            lambda: profile((("A", ".5"), ("A", ".4"))),
            lambda: ClassRule("A", True),
        ):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    invalid()


if __name__ == "__main__":
    unittest.main()
