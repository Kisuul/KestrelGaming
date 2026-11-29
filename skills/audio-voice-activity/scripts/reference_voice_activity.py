"""Confirm speech boundaries from clocked scores and compare interval durations."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from reference_event_segmentation import MAX_FEATURE_FRAMES, FeatureFrame, FeatureGrid
from reference_oscilloscope import MAX_SAMPLE_INDEX, ScopeEpoch, _check_integer
from reference_pitch_tracking import Scalar, _scalar


Interval = tuple[int, int]
EndReason = Literal["release", "gap", "end_of_observation"]


@dataclass(frozen=True)
class ActivityRule:
    onset_threshold: Scalar
    release_threshold: Scalar
    onset_cells: int
    release_cells: int

    def __post_init__(self) -> None:
        onset = _scalar(self.onset_threshold, "onset threshold")
        release = _scalar(self.release_threshold, "release threshold")
        if release > onset:
            raise ValueError("the release threshold must be at or below the onset threshold")
        _check_integer(self.onset_cells, "onset cells", 1, MAX_FEATURE_FRAMES)
        _check_integer(self.release_cells, "release cells", 1, MAX_FEATURE_FRAMES)
        object.__setattr__(self, "onset_threshold", onset)
        object.__setattr__(self, "release_threshold", release)


@dataclass(frozen=True)
class ActivityBoundary:
    kind: Literal["onset", "release"]
    sample: int
    ready_sample_exclusive: int

    @property
    def readiness_delay_samples(self) -> int:
        return self.ready_sample_exclusive - self.sample


@dataclass(frozen=True)
class SpeechSpan:
    onset: ActivityBoundary
    end_sample_exclusive: int
    end_reason: EndReason
    release: ActivityBoundary | None = None

    @property
    def interval(self) -> Interval:
        return self.onset.sample, self.end_sample_exclusive


@dataclass(frozen=True)
class ScoreGap:
    interval: Interval
    ready_sample_exclusive: int


def _interval(value: Interval, origin: int) -> Interval:
    if type(value) is not tuple or len(value) != 2:
        raise ValueError("provide a half-open sample interval")
    start, end = value
    _check_integer(start, "interval start", origin, MAX_SAMPLE_INDEX - 1)
    _check_integer(end, "interval end", start + 1, MAX_SAMPLE_INDEX)
    return start, end


def _intervals(values: tuple[Interval, ...], origin: int) -> tuple[Interval, ...]:
    if type(values) is not tuple or len(values) > MAX_FEATURE_FRAMES:
        raise ValueError("provide a bounded tuple of sample intervals")
    for value in values:
        _interval(value, origin)
    if any(a[1] > b[0] for a, b in zip(values, values[1:])):
        raise ValueError("intervals must be ordered and disjoint")
    return values


def _intersect(left: tuple[Interval, ...], right: tuple[Interval, ...]) -> tuple[Interval, ...]:
    matches = []
    i = j = 0
    while i < len(left) and j < len(right):
        a, b = left[i], right[j]
        start, end = max(a[0], b[0]), min(a[1], b[1])
        if start < end:
            matches.append((start, end))
        if a[1] <= b[1]:
            i += 1
        if b[1] <= a[1]:
            j += 1
    return tuple(matches)


def _duration(intervals: tuple[Interval, ...]) -> int:
    return sum(end - start for start, end in intervals)


@dataclass(frozen=True)
class ActivityTrack:
    epoch: ScopeEpoch
    observed_intervals: tuple[Interval, ...]
    speech_intervals: tuple[Interval, ...]

    def __post_init__(self) -> None:
        if type(self.epoch) is not ScopeEpoch:
            raise ValueError("activity intervals need a sample-clock epoch")
        observed = _intervals(self.observed_intervals, self.epoch.origin_sample)
        speech = _intervals(self.speech_intervals, self.epoch.origin_sample)
        if _duration(_intersect(speech, observed)) != _duration(speech):
            raise ValueError("speech intervals must lie within observed or annotated support")


@dataclass(frozen=True)
class VoiceActivityResult:
    grid: FeatureGrid
    rule: ActivityRule
    track: ActivityTrack
    spans: tuple[SpeechSpan, ...]
    score_frames: tuple[FeatureFrame, ...]
    gaps: tuple[ScoreGap, ...]


class VoiceActivityDetector:
    """Confirm boundaries on hop-sized cells that start with the analysis windows."""

    def __init__(self, grid: FeatureGrid, rule: ActivityRule) -> None:
        if type(grid) is not FeatureGrid or len(grid.units) != 1 or type(rule) is not ActivityRule:
            raise ValueError("provide a one-score feature grid and an activity rule")
        self._grid = grid
        self._rule = rule
        self._next_index = 0
        self._ready = grid.first_start_sample
        self._pending_sample = None
        self._pending_count = 0
        self._onset: ActivityBoundary | None = None
        self._spans: list[SpeechSpan] = []
        self._frames: list[FeatureFrame] = []
        self._observed: list[Interval] = []
        self._gaps: list[ScoreGap] = []
        self._result: VoiceActivityResult | None = None

    def _clear_pending(self) -> None:
        self._pending_count = 0
        self._pending_sample = None

    def _close(self, end: int, reason: EndReason, release: ActivityBoundary | None = None) -> None:
        if self._onset is not None:
            self._spans.append(SpeechSpan(self._onset, end, reason, release))
            self._onset = None
        self._clear_pending()

    def _consume(self, frame: FeatureFrame) -> ActivityBoundary | None:
        start = frame.support.start_sample
        end = start + self._grid.hop_samples
        if self._observed and self._observed[-1][1] == start:
            self._observed[-1] = self._observed[-1][0], end
        else:
            self._observed.append((start, end))
        self._ready = max(self._ready, frame.support.ready_sample_exclusive)
        score, = frame.values
        active = self._onset is not None
        qualifies = score < self._rule.release_threshold if active else score >= self._rule.onset_threshold
        if not qualifies:
            self._clear_pending()
            return None
        if self._pending_count == 0:
            self._pending_sample = start
        self._pending_count += 1
        required = self._rule.release_cells if active else self._rule.onset_cells
        if self._pending_count < required:
            return None
        boundary = ActivityBoundary("release" if active else "onset", self._pending_sample, self._ready)
        if active:
            self._close(boundary.sample, "release", boundary)
        else:
            self._onset = boundary
            self._clear_pending()
        return boundary

    def push(self, frames: tuple[FeatureFrame, ...]) -> tuple[ActivityBoundary, ...]:
        """Consume a batch of ready scores and emit newly confirmed boundaries."""
        if self._result is not None:
            raise ValueError("the observation has ended")
        if type(frames) is not tuple or self._next_index + len(frames) > MAX_FEATURE_FRAMES:
            raise ValueError("provide a tuple within the feature cell limit")
        for index, frame in enumerate(frames, self._next_index):
            if type(frame) is not FeatureFrame or frame.grid != self._grid or frame.index != index:
                raise ValueError("scores must be consecutive on the declared feature grid")
            if frame.values is None:
                raise ValueError("record unavailable cells with gap")
        boundaries = []
        for frame in frames:
            boundary = self._consume(frame)
            if boundary is not None:
                boundaries.append(boundary)
        self._frames.extend(frames)
        self._next_index += len(frames)
        return tuple(boundaries)

    def gap(self, cells: int, *, ready_sample_exclusive: int) -> ScoreGap:
        """Record unavailable decision cells and the frame where that evidence was ready."""
        if self._result is not None:
            raise ValueError("the observation has ended")
        _check_integer(cells, "unavailable cells", 1, MAX_FEATURE_FRAMES - self._next_index)
        start = self._grid.start_sample(self._next_index)
        end = self._grid.start_sample(self._next_index + cells - 1) + self._grid.hop_samples
        _check_integer(ready_sample_exclusive, "gap readiness", start, MAX_SAMPLE_INDEX)
        self._close(start, "gap")
        gap = ScoreGap((start, end), ready_sample_exclusive)
        self._ready = max(self._ready, gap.ready_sample_exclusive)
        self._gaps.append(gap)
        self._next_index += cells
        return gap

    def finish(self) -> VoiceActivityResult:
        """End the observation and retain any speech span truncated by that end."""
        if self._result is None:
            end = self._grid.first_start_sample + self._next_index * self._grid.hop_samples
            self._close(end, "end_of_observation")
            track = ActivityTrack(self._grid.epoch, tuple(self._observed), tuple(span.interval for span in self._spans))
            self._result = VoiceActivityResult(self._grid, self._rule, track, tuple(self._spans),
                                               tuple(self._frames), tuple(self._gaps))
        return self._result


@dataclass(frozen=True)
class DurationScore:
    epoch: ScopeEpoch
    evaluation_interval: Interval
    common_intervals: tuple[Interval, ...]
    true_positive_samples: int
    false_positive_samples: int
    false_negative_samples: int
    true_negative_samples: int
    excluded_reference_speech_samples: int

    @property
    def scored_samples(self) -> int:
        return _duration(self.common_intervals)

    @property
    def excluded_samples(self) -> int:
        return self.evaluation_interval[1] - self.evaluation_interval[0] - self.scored_samples

    @property
    def miss_rate(self) -> Fraction | None:
        total = self.true_positive_samples + self.false_negative_samples
        return Fraction(self.false_negative_samples, total) if total else None

    @property
    def false_alarm_rate(self) -> Fraction | None:
        total = self.false_positive_samples + self.true_negative_samples
        return Fraction(self.false_positive_samples, total) if total else None

    @property
    def f1(self) -> Fraction | None:
        twice_tp = 2 * self.true_positive_samples
        total = twice_tp + self.false_positive_samples + self.false_negative_samples
        return Fraction(twice_tp, total) if total else None


def score_durations(prediction: ActivityTrack, reference: ActivityTrack, evaluation: Interval) -> DurationScore:
    """Score speech duration on the intersection of observed and annotated support."""
    if type(prediction) is not ActivityTrack or type(reference) is not ActivityTrack:
        raise ValueError("supply prediction and reference activity tracks")
    if prediction.epoch != reference.epoch:
        raise ValueError("prediction and reference must use the same sample epoch and tap")
    window = (_interval(evaluation, prediction.epoch.origin_sample),)
    annotated = _intersect(reference.observed_intervals, window)
    common = _intersect(prediction.observed_intervals, annotated)
    predicted_speech = _intersect(prediction.speech_intervals, common)
    reference_speech = _intersect(reference.speech_intervals, common)
    true_positive = _duration(_intersect(predicted_speech, reference_speech))
    false_positive = _duration(predicted_speech) - true_positive
    false_negative = _duration(reference_speech) - true_positive
    true_negative = _duration(common) - true_positive - false_positive - false_negative
    excluded_speech = _duration(_intersect(reference.speech_intervals, window)) - _duration(reference_speech)
    return DurationScore(prediction.epoch, evaluation, common, true_positive, false_positive, false_negative,
                         true_negative, excluded_speech)
