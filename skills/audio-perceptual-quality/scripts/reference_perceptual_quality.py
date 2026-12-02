"""Offline paired-error diagnostics and summaries of supplied quality ratings."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction

from reference_channel_mapping import ChannelMatrix
from reference_codec_artifacts import _clock, _finite_rational, _mean_square, _power_db
from reference_dropout_detection import FrameInterval
from reference_oscilloscope import CaptureWindow, MAX_SAMPLE_INDEX, ScopeEpoch, _check_integer, _is_label
from reference_surround_analysis import _route_power, _second_moments


Scalar = int | float | Fraction
MAX_TRACK_FRAMES = 4096
MAX_RATING_TRIALS = 4096
MAX_RATING_GROUPS = 64


@dataclass(frozen=True)
class CaptureTrack:
    epoch: ScopeEpoch
    windows: tuple[CaptureWindow, ...]

    def __post_init__(self) -> None:
        if type(self.epoch) is not ScopeEpoch:
            raise ValueError("a capture track requires a sample-clock epoch")
        if type(self.windows) not in (tuple, list) or len(self.windows) > MAX_TRACK_FRAMES:
            raise ValueError("supply a bounded list of capture windows")
        windows = tuple(self.windows)
        if any(type(window) is not CaptureWindow or window.epoch != self.epoch for window in windows):
            raise ValueError("use complete capture windows from the declared epoch and tap")
        if sum(window.frame_count for window in windows) > MAX_TRACK_FRAMES:
            raise ValueError(f"capture track exceeds {MAX_TRACK_FRAMES} frames")
        if any(first.end_sample_exclusive > second.start_sample
               for first, second in zip(windows, windows[1:])):
            raise ValueError("capture windows must be in order without overlaps")
        object.__setattr__(self, "windows", windows)


@dataclass(frozen=True)
class ErrorWindow:
    interval: FrameInterval
    reference_frames: int
    degraded_frames: int
    paired_frames: int
    power_reference: Fraction
    channel_mean_squares: tuple[Fraction, ...] | None
    mix_mean_squares: tuple[Fraction, ...] | None

    @property
    def complete(self) -> bool:
        return self.paired_frames == self.interval.frames

    @property
    def mean_channel_power(self) -> Fraction | None:
        if self.channel_mean_squares is None:
            return None
        return sum(self.channel_mean_squares) / len(self.channel_mean_squares)

    @property
    def channel_levels_db(self) -> tuple[float, ...] | None:
        if self.channel_mean_squares is None:
            return None
        return tuple(_power_db(power / self.power_reference) for power in self.channel_mean_squares)

    @property
    def mix_levels_db(self) -> tuple[float, ...] | None:
        if self.mix_mean_squares is None:
            return None
        return tuple(_power_db(power / self.power_reference) for power in self.mix_mean_squares)


@dataclass(frozen=True)
class ErrorAnalysis:
    reference: CaptureTrack
    degraded: CaptureTrack
    offset_samples: int
    alignment_id: str
    window_frames: int
    mix: ChannelMatrix | None
    whole: ErrorWindow
    windows: tuple[ErrorWindow, ...]
    trailing: ErrorWindow | None

    def worst_channel_windows(self, channel_id: str) -> tuple[FrameInterval, ...]:
        labels = self.reference.epoch.channel_ids
        if not _is_label(channel_id) or channel_id not in labels:
            raise ValueError("select a declared source channel")
        return _worst_windows(self.windows, labels.index(channel_id), mixed=False)

    def worst_mix_windows(self, channel_id: str) -> tuple[FrameInterval, ...]:
        if self.mix is None or not _is_label(channel_id) or channel_id not in self.mix.target.labels:
            raise ValueError("select a declared mix output")
        return _worst_windows(self.windows, self.mix.target.labels.index(channel_id), mixed=True)


def _worst_windows(windows: tuple[ErrorWindow, ...], index: int, *, mixed: bool) -> tuple[FrameInterval, ...]:
    measured = []
    for window in windows:
        powers = window.mix_mean_squares if mixed else window.channel_mean_squares
        if powers is not None:
            measured.append((powers[index], window.interval))
    maximum = max((power for power, _ in measured), default=None)
    return tuple(interval for power, interval in measured if power == maximum)


def _sample_index(
    track: CaptureTrack, channel_ids: tuple[str, ...], offset_samples: int,
) -> dict[int, tuple[Fraction, ...]]:
    """Index each tap using reference coordinates and declared channel identities."""
    indices = tuple(track.epoch.channel_ids.index(label) for label in channel_ids)
    samples = {}
    for window in track.windows:
        planes = tuple(window.planes[index] for index in indices)
        for index, frame in enumerate(zip(*planes, strict=True), start=window.start_sample - offset_samples):
            samples[index] = tuple(map(Fraction, frame))
    return samples


def _error_window(
    interval: FrameInterval, reference: dict[int, tuple[Fraction, ...]],
    degraded: dict[int, tuple[Fraction, ...]], power_reference: Fraction, mix: ChannelMatrix | None,
) -> ErrorWindow:
    positions = range(interval.start_sample, interval.end_sample_exclusive)
    available_reference = sum(position in reference for position in positions)
    available_degraded = sum(position in degraded for position in positions)
    paired = sum(position in reference and position in degraded for position in positions)
    channel_powers = mix_powers = None
    if paired == interval.frames:
        differences = (
            tuple(y - x for x, y in zip(reference[position], degraded[position], strict=True))
            for position in positions
        )
        residuals = tuple(zip(*differences, strict=True))
        if mix is None:
            channel_powers = tuple(_mean_square(plane) for plane in residuals)
        else:
            moments = _second_moments(residuals)
            channel_powers = tuple(row[index] for index, row in enumerate(moments))
            mix_powers = tuple(_route_power(row, moments) for row in mix.coefficients)
    return ErrorWindow(
        interval, available_reference, available_degraded, paired, power_reference, channel_powers, mix_powers,
    )


def analyze_error(
    reference: CaptureTrack, degraded: CaptureTrack, *, interval: FrameInterval, window_frames: int,
    offset_samples: int, alignment_id: str, power_reference: Scalar, mix: ChannelMatrix | None = None,
) -> ErrorAnalysis:
    """Measure complete paired support at a supplied integer offset and fixed window origin."""
    if type(reference) is not CaptureTrack or type(degraded) is not CaptureTrack:
        raise ValueError("supply two clocked capture tracks")
    if type(interval) is not FrameInterval or interval.start_sample < reference.epoch.origin_sample:
        raise ValueError("request an interval within the reference epoch")
    _check_integer(interval.frames, "requested interval length", 1, MAX_TRACK_FRAMES)
    _check_integer(window_frames, "window width", 1, MAX_TRACK_FRAMES)
    _check_integer(offset_samples, "signed sample offset", -MAX_SAMPLE_INDEX, MAX_SAMPLE_INDEX)
    if not _is_label(alignment_id):
        raise ValueError("identify the evidence for the offset")
    if _clock(reference.epoch) != _clock(degraded.epoch) or reference.epoch.units != degraded.epoch.units:
        raise ValueError("map both captures to the same clock, epoch, rate, and amplitude units")
    channels = reference.epoch.channel_ids
    if set(channels) != set(degraded.epoch.channel_ids):
        raise ValueError("identify the same channels in both captures")
    if mix is not None and (type(mix) is not ChannelMatrix or mix.source.labels != channels):
        raise ValueError("the mix must use the ordered source channels")
    db_reference = _finite_rational(power_reference, "power reference")
    if db_reference <= 0:
        raise ValueError("the power reference must be positive")

    clean = _sample_index(reference, channels, 0)
    impaired = _sample_index(degraded, channels, offset_samples)
    whole = _error_window(interval, clean, impaired, db_reference, mix)
    tail_start = interval.end_sample_exclusive - interval.frames % window_frames
    windows = tuple(
        _error_window(FrameInterval(start, start + window_frames), clean, impaired, db_reference, mix)
        for start in range(interval.start_sample, tail_start, window_frames)
    )
    trailing = None
    if tail_start < interval.end_sample_exclusive:
        remaining = FrameInterval(tail_start, interval.end_sample_exclusive)
        trailing = _error_window(remaining, clean, impaired, db_reference, mix)
    return ErrorAnalysis(reference, degraded, offset_samples, alignment_id, window_frames, mix, whole, windows, trailing)


@dataclass(frozen=True)
class RatingDesign:
    study_id: str
    method_id: str
    scale_id: str
    score_bounds: tuple[Scalar, Scalar]
    system_ids: tuple[str, ...]
    clip_weights: tuple[tuple[str, Scalar], ...]

    def __post_init__(self) -> None:
        if not all(map(_is_label, (self.study_id, self.method_id, self.scale_id))):
            raise ValueError("identify the study, method, and scale")
        if type(self.score_bounds) is not tuple or len(self.score_bounds) != 2:
            raise ValueError("supply lower and upper scale limits")
        low, high = (_finite_rational(value, "scale limit") for value in self.score_bounds)
        if low >= high:
            raise ValueError("rating scale limits must increase")
        systems = self.system_ids
        if (type(systems) is not tuple or not 1 <= len(systems) <= MAX_RATING_GROUPS
                or not all(map(_is_label, systems)) or len(set(systems)) != len(systems)):
            raise ValueError("declare unique study system IDs")
        if type(self.clip_weights) is not tuple or not 1 <= len(self.clip_weights) <= MAX_RATING_GROUPS:
            raise ValueError("declare bounded target clip weights")
        weights = []
        for row in self.clip_weights:
            if type(row) is not tuple or len(row) != 2 or not _is_label(row[0]):
                raise ValueError("each clip weight requires a clip ID and a weight")
            weight = _finite_rational(row[1], "target clip weight")
            if weight < 0:
                raise ValueError("target weights must be nonnegative")
            weights.append((row[0], weight))
        if len({clip for clip, _ in weights}) != len(weights) or not any(weight for _, weight in weights):
            raise ValueError("use unique clip IDs and a positive total target weight")
        object.__setattr__(self, "score_bounds", (low, high))
        object.__setattr__(self, "clip_weights", tuple(weights))


@dataclass(frozen=True)
class RatingTrial:
    trial_id: str
    system_id: str
    clip_id: str
    listener_id: str
    rating: Scalar | None
    absence_reason: str | None = None

    def __post_init__(self) -> None:
        if not all(map(_is_label, (self.trial_id, self.system_id, self.clip_id, self.listener_id))):
            raise ValueError("identify the trial, system, clip, and listener")
        if self.rating is None:
            if not _is_label(self.absence_reason):
                raise ValueError("record the reason for an absent rating")
        else:
            if self.absence_reason is not None:
                raise ValueError("an observed rating has no absence reason")
            object.__setattr__(self, "rating", _finite_rational(self.rating, "rating"))


@dataclass(frozen=True)
class ClipRatings:
    clip_id: str
    weight: Fraction
    observed: int
    absent: int
    score_sum: Fraction

    @property
    def mean(self) -> Fraction | None:
        return self.score_sum / self.observed if self.observed else None


@dataclass(frozen=True)
class SystemRatings:
    system_id: str
    clips: tuple[ClipRatings, ...]
    target_weight_coverage: Fraction
    target_weighted_mean: Fraction | None

    @property
    def observed(self) -> int:
        return sum(clip.observed for clip in self.clips)

    @property
    def absent(self) -> int:
        return sum(clip.absent for clip in self.clips)

    @property
    def pooled_mean(self) -> Fraction | None:
        return sum(clip.score_sum for clip in self.clips) / self.observed if self.observed else None


@dataclass(frozen=True)
class RatingSummary:
    design: RatingDesign
    trials: tuple[RatingTrial, ...]
    systems: tuple[SystemRatings, ...]


def _clip_summary(clip_id: str, weight: Fraction, trials: list[RatingTrial]) -> ClipRatings:
    scores = [trial.rating for trial in trials if trial.rating is not None]
    return ClipRatings(clip_id, weight, len(scores), len(trials) - len(scores), sum(scores, Fraction(0)))


def aggregate_ratings(design: RatingDesign, trials: tuple[RatingTrial, ...]) -> RatingSummary:
    """Pool observed responses and apply a common target clip mix where supported."""
    if type(design) is not RatingDesign:
        raise ValueError("supply a declared rating design")
    if (type(trials) not in (tuple, list) or len(trials) > MAX_RATING_TRIALS
            or any(type(trial) is not RatingTrial for trial in trials)):
        raise ValueError(f"supply at most {MAX_RATING_TRIALS} rating trials")
    trials = tuple(trials)
    if len({trial.trial_id for trial in trials}) != len(trials):
        raise ValueError("trial IDs must be unique")
    groups = defaultdict(list)
    low, high = design.score_bounds
    clips = {clip for clip, _ in design.clip_weights}
    for trial in trials:
        if trial.system_id not in design.system_ids or trial.clip_id not in clips:
            raise ValueError("each trial must use a declared system and clip")
        if trial.rating is not None and not low <= trial.rating <= high:
            raise ValueError("each rating must fall within the declared scale")
        groups[trial.system_id, trial.clip_id].append(trial)

    systems = []
    total_weight = sum(weight for _, weight in design.clip_weights)
    for system_id in design.system_ids:
        cells = tuple(_clip_summary(clip_id, weight, groups[system_id, clip_id])
                      for clip_id, weight in design.clip_weights)
        observed_weight = sum(cell.weight for cell in cells if cell.observed)
        coverage = observed_weight / total_weight
        target_mean = None
        if coverage == 1:
            target_mean = sum(cell.weight * cell.mean for cell in cells if cell.weight) / total_weight
        systems.append(SystemRatings(system_id, cells, coverage, target_mean))
    return RatingSummary(design, trials, tuple(systems))
