"""Offline clip-level metrics and checks for recording and group leakage."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from itertools import groupby
from typing import Literal

from reference_oscilloscope import _is_label
from reference_pitch_tracking import Scalar, _scalar


MAX_CLIPS = 4096
MAX_CLASSES = 64
MAX_GROUP_KEYS = 16
MAX_MEMBERSHIPS = 64
SOURCE_KEY = "source"
Annotation = Literal["present", "absent", "unknown", "unreviewed"]


def _labels(values: tuple[str, ...], limit: int) -> bool:
    return (type(values) is tuple and len(values) <= limit
            and all(map(_is_label, values)) and len(set(values)) == len(values))


@dataclass(frozen=True)
class ClipAssignment:
    clip_id: str
    partition: str
    source_ids: tuple[str, ...]
    memberships: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not all(map(_is_label, (self.clip_id, self.partition))):
            raise ValueError("identify the clip and partition")
        if not _labels(self.source_ids, MAX_MEMBERSHIPS) or not self.source_ids:
            raise ValueError("provide distinct original source IDs for the clip")
        groups = self.memberships
        if (type(groups) is not tuple or len(groups) > MAX_MEMBERSHIPS
                or any(type(pair) is not tuple or len(pair) != 2 or not all(map(_is_label, pair))
                       for pair in groups)):
            raise ValueError("group memberships require bounded key and group ID pairs")
        if len(set(groups)) != len(groups) or any(key == SOURCE_KEY for key, _ in groups):
            raise ValueError("use distinct memberships and supply source IDs separately")


@dataclass(frozen=True)
class SplitConflict:
    key: str
    group_id: str
    clips_by_partition: tuple[tuple[str, tuple[str, ...]], ...]


@dataclass(frozen=True)
class MissingMembership:
    clip_id: str
    partition: str
    key: str


@dataclass(frozen=True)
class SplitAudit:
    manifest: tuple[ClipAssignment, ...]
    required_group_keys: tuple[str, ...]
    conflicts: tuple[SplitConflict, ...]
    missing_memberships: tuple[MissingMembership, ...]

    @property
    def qualified(self) -> bool:
        return bool(self.manifest) and not self.conflicts and not self.missing_memberships


def audit_split(manifest: tuple[ClipAssignment, ...], *, group_keys: tuple[str, ...] = ()) -> SplitAudit:
    """Check each source or required group independently across supplied partitions."""
    if (type(manifest) not in (tuple, list) or len(manifest) > MAX_CLIPS
            or any(type(clip) is not ClipAssignment for clip in manifest)):
        raise ValueError(f"supply at most {MAX_CLIPS} clip assignments")
    manifest = tuple(manifest)
    if len({clip.clip_id for clip in manifest}) != len(manifest):
        raise ValueError("clip IDs must be unique in the split manifest")
    if not _labels(group_keys, MAX_GROUP_KEYS) or SOURCE_KEY in group_keys:
        raise ValueError("declare unique additional group keys. Source is already required")

    grouped = defaultdict(lambda: defaultdict(list))
    missing = []
    for clip in manifest:
        for source in clip.source_ids:
            grouped[SOURCE_KEY, source][clip.partition].append(clip.clip_id)
        available = set()
        for key, group_id in clip.memberships:
            if key in group_keys:
                grouped[key, group_id][clip.partition].append(clip.clip_id)
                available.add(key)
        missing.extend(MissingMembership(clip.clip_id, clip.partition, key)
                       for key in group_keys if key not in available)

    conflicts = tuple(
        SplitConflict(key, group_id, tuple((partition, tuple(sorted(ids)))
                                          for partition, ids in sorted(partitions.items())))
        for (key, group_id), partitions in sorted(grouped.items()) if len(partitions) > 1
    )
    return SplitAudit(manifest, group_keys, conflicts, tuple(missing))


@dataclass(frozen=True)
class ClassRule:
    class_id: str
    threshold: Scalar

    def __post_init__(self) -> None:
        if not _is_label(self.class_id):
            raise ValueError("identify the class")
        object.__setattr__(self, "threshold", _scalar(self.threshold, "decision threshold"))


@dataclass(frozen=True)
class EvaluationProfile:
    ontology_id: str
    annotation_policy_id: str
    model_id: str
    frontend_id: str
    score_scale: str
    class_rules: tuple[ClassRule, ...]

    def __post_init__(self) -> None:
        if not all(map(_is_label, (self.ontology_id, self.annotation_policy_id, self.model_id,
                                   self.frontend_id, self.score_scale))):
            raise ValueError("identify the ontology, annotation policy, model, frontend, and score scale")
        rules = self.class_rules
        if (type(rules) is not tuple or not 1 <= len(rules) <= MAX_CLASSES
                or any(type(rule) is not ClassRule for rule in rules)
                or len({rule.class_id for rule in rules}) != len(rules)):
            raise ValueError(f"declare 1 to {MAX_CLASSES} unique class rules")


@dataclass(frozen=True)
class ClassObservation:
    class_id: str
    annotation: Annotation
    score: Scalar | None

    def __post_init__(self) -> None:
        if not _is_label(self.class_id):
            raise ValueError("identify the observed class")
        if type(self.annotation) is not str or self.annotation not in ("present", "absent", "unknown", "unreviewed"):
            raise ValueError("declare one of the four annotation states")
        if self.score is not None:
            object.__setattr__(self, "score", _scalar(self.score, "class score"))
        elif self.annotation in ("present", "absent"):
            raise ValueError("an eligible annotation requires a score")


@dataclass(frozen=True)
class ClipObservation:
    clip_id: str
    classes: tuple[ClassObservation, ...]

    def __post_init__(self) -> None:
        if not _is_label(self.clip_id):
            raise ValueError("identify the scored clip")
        values = self.classes
        if (type(values) is not tuple or not 1 <= len(values) <= MAX_CLASSES
                or any(type(value) is not ClassObservation for value in values)
                or len({value.class_id for value in values}) != len(values)):
            raise ValueError("provide unique class observations for the clip")


@dataclass(frozen=True)
class ConfusionCounts:
    true_positives: int
    false_positives: int
    false_negatives: int
    true_negatives: int

    @property
    def positive_support(self) -> int:
        return self.true_positives + self.false_negatives

    @property
    def negative_support(self) -> int:
        return self.false_positives + self.true_negatives

    @property
    def precision(self) -> Fraction | None:
        predicted_positive = self.true_positives + self.false_positives
        return Fraction(self.true_positives, predicted_positive) if predicted_positive else None

    @property
    def recall(self) -> Fraction | None:
        return Fraction(self.true_positives, self.positive_support) if self.positive_support else None

    @property
    def f1(self) -> Fraction | None:
        numerator = 2 * self.true_positives
        denominator = numerator + self.false_positives + self.false_negatives
        return Fraction(numerator, denominator) if denominator else None


@dataclass(frozen=True)
class RankedThreshold:
    threshold: Fraction
    counts: ConfusionCounts


@dataclass(frozen=True)
class ClassResult:
    rule: ClassRule
    counts: ConfusionCounts
    unknown_count: int
    unreviewed_count: int
    ranking: tuple[RankedThreshold, ...]
    average_precision: Fraction | None


def _mean_defined(values: tuple[Fraction | None, ...]) -> Fraction | None:
    observed = tuple(value for value in values if value is not None)
    return sum(observed) / len(observed) if observed else None


@dataclass(frozen=True)
class ClipEvaluation:
    profile: EvaluationProfile
    split: SplitAudit
    partition: str
    observations: tuple[ClipObservation, ...]
    classes: tuple[ClassResult, ...]
    pooled_counts: ConfusionCounts

    @property
    def micro_f1(self) -> Fraction | None:
        return self.pooled_counts.f1

    @property
    def macro_f1(self) -> Fraction | None:
        return _mean_defined(tuple(item.counts.f1 for item in self.classes))

    @property
    def mean_average_precision(self) -> Fraction | None:
        return _mean_defined(tuple(item.average_precision for item in self.classes))

    @property
    def macro_f1_classes(self) -> tuple[str, ...]:
        return tuple(item.rule.class_id for item in self.classes if item.counts.f1 is not None)

    @property
    def mean_ap_classes(self) -> tuple[str, ...]:
        return tuple(item.rule.class_id for item in self.classes if item.average_precision is not None)


def _rank_points(
    evidence: list[tuple[Fraction, bool]], positives: int, negatives: int,
) -> tuple[tuple[RankedThreshold, ...], Fraction | None]:
    ordered = sorted(evidence, key=lambda item: item[0], reverse=True)
    tp = fp = 0
    points = []
    average_precision = Fraction(0) if positives else None
    for threshold, group in groupby(ordered, key=lambda item: item[0]):
        labels = tuple(positive for _, positive in group)
        added_positives = sum(labels)
        tp += added_positives
        fp += len(labels) - added_positives
        counts = ConfusionCounts(tp, fp, positives - tp, negatives - fp)
        points.append(RankedThreshold(threshold, counts))
        if average_precision is not None:
            average_precision += Fraction(added_positives, positives) * counts.precision
    return tuple(points), average_precision


def _score_class(rule: ClassRule, observations: list[ClassObservation]) -> ClassResult:
    evidence = [(item.score, item.annotation == "present") for item in observations
                if item.annotation in ("present", "absent")]
    positives = sum(positive for _, positive in evidence)
    negatives = len(evidence) - positives
    tp = sum(positive for score, positive in evidence if score >= rule.threshold)
    fp = sum(not positive for score, positive in evidence if score >= rule.threshold)
    counts = ConfusionCounts(tp, fp, positives - tp, negatives - fp)
    points, ap = _rank_points(evidence, positives, negatives)
    return ClassResult(
        rule, counts,
        sum(item.annotation == "unknown" for item in observations),
        sum(item.annotation == "unreviewed" for item in observations),
        points, ap,
    )


def evaluate_clips(
    profile: EvaluationProfile, split: SplitAudit, partition: str, observations: tuple[ClipObservation, ...],
) -> ClipEvaluation:
    """Score exactly the annotated clip roster of one partition in a qualified audit."""
    if type(profile) is not EvaluationProfile or type(split) is not SplitAudit or not split.qualified:
        raise ValueError("supply an evaluation profile and a qualified split audit")
    if not _is_label(partition):
        raise ValueError("identify the evaluation partition")
    if (type(observations) not in (list, tuple) or len(observations) > MAX_CLIPS
            or any(type(item) is not ClipObservation for item in observations)):
        raise ValueError("supply bounded clip observations")
    observations = tuple(observations)

    expected = {clip.clip_id for clip in split.manifest if clip.partition == partition}
    scored = {clip.clip_id for clip in observations}
    if not expected or scored != expected or len(scored) != len(observations):
        raise ValueError("observed clips must match the complete audited partition roster")

    by_class = {rule.class_id: [] for rule in profile.class_rules}
    for clip in observations:
        if {item.class_id for item in clip.classes} != by_class.keys():
            raise ValueError("declare an annotation state for every class on each clip")
        for item in clip.classes:
            by_class[item.class_id].append(item)

    results = tuple(_score_class(rule, by_class[rule.class_id]) for rule in profile.class_rules)
    pooled = ConfusionCounts(
        sum(item.counts.true_positives for item in results),
        sum(item.counts.false_positives for item in results),
        sum(item.counts.false_negatives for item in results),
        sum(item.counts.true_negatives for item in results),
    )
    return ClipEvaluation(profile, split, partition, observations, results, pooled)
