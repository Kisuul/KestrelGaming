"""Offline word-error scoring, paired envelopes, and a single-band energy model."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import exp, expm1, hypot, pi, sin
from typing import Literal

from reference_cross_correlation import LagProfile, LagScore, _clock, _score_lag
from reference_event_segmentation import FeatureFrame, FeatureGrid, MAX_FEATURE_FRAMES
from reference_oscilloscope import MAX_SAMPLE_INDEX, _check_integer, _is_label
from reference_pitch_tracking import Scalar, _scalar


MAX_TOKENS = 512
MAX_TRIALS = 4096
MAX_ALIGNMENT_CELLS = 1_048_576
PEARSON = LagProfile((0, 0), 2, "pearson")
SMALL_ARGUMENT = Fraction(1, 2**52)
PI = Fraction(pi)
EnvelopeStatus = Literal["measured", "incomplete_support", "insufficient_pairs", "zero_variance"]


def _tokens(values: tuple[str, ...], label: str) -> tuple[str, ...]:
    if type(values) not in (tuple, list) or len(values) > MAX_TOKENS or not all(map(_is_label, values)):
        raise ValueError(f"{label} must contain at most {MAX_TOKENS} nonempty normalized tokens")
    return tuple(values)


@dataclass(frozen=True)
class TranscriptTrial:
    utterance_id: str
    reference: tuple[str, ...]
    hypothesis: tuple[str, ...] | None
    exclusion_reason: str | None = None

    def __post_init__(self) -> None:
        if not _is_label(self.utterance_id):
            raise ValueError("supply an utterance ID")
        object.__setattr__(self, "reference", _tokens(self.reference, "reference"))
        if self.hypothesis is None:
            if not _is_label(self.exclusion_reason):
                raise ValueError("give a reason for an unavailable hypothesis")
        else:
            if self.exclusion_reason is not None:
                raise ValueError("an observed hypothesis is scored, including an empty one")
            object.__setattr__(self, "hypothesis", _tokens(self.hypothesis, "hypothesis"))


@dataclass(frozen=True)
class WordCounts:
    hits: int = 0
    substitutions: int = 0
    deletions: int = 0
    insertions: int = 0

    @property
    def reference_words(self) -> int:
        return self.hits + self.substitutions + self.deletions

    @property
    def hypothesis_words(self) -> int:
        return self.hits + self.substitutions + self.insertions

    @property
    def error_count(self) -> int:
        return self.substitutions + self.deletions + self.insertions

    @property
    def word_error_rate(self) -> Fraction | None:
        return Fraction(self.error_count, self.reference_words) if self.reference_words else None


@dataclass(frozen=True)
class ScoredUtterance:
    trial: TranscriptTrial
    counts: WordCounts | None


@dataclass(frozen=True)
class RecognizerScore:
    condition_id: str
    recognizer_id: str
    normalization_id: str
    utterances: tuple[ScoredUtterance, ...]
    counts: WordCounts

    @property
    def excluded_reference_words(self) -> int:
        return sum(len(row.trial.reference) for row in self.utterances if row.counts is None)


def _word_counts(reference: tuple[str, ...], hypothesis: tuple[str, ...]) -> WordCounts:
    previous = [WordCounts(insertions=index) for index in range(len(hypothesis) + 1)]
    for index, target in enumerate(reference, start=1):
        current = [WordCounts(deletions=index)]
        for column, word in enumerate(hypothesis, start=1):
            diagonal, deletion, insertion = previous[column - 1], previous[column], current[-1]
            same = target == word
            choices = (
                WordCounts(diagonal.hits + same, diagonal.substitutions + (not same),
                           diagonal.deletions, diagonal.insertions),
                WordCounts(deletion.hits, deletion.substitutions, deletion.deletions + 1, deletion.insertions),
                WordCounts(insertion.hits, insertion.substitutions, insertion.deletions, insertion.insertions + 1),
            )
            # Minimum preserves the predecessor order for equal edit costs.
            current.append(min(choices, key=lambda counts: counts.error_count))
        previous = current
    return previous[-1]


def score_recognizer(
    trials: tuple[TranscriptTrial, ...], *, condition_id: str, recognizer_id: str, normalization_id: str,
) -> RecognizerScore:
    """Pool unit-cost edit counts over observed utterances in one condition."""
    if not all(map(_is_label, (condition_id, recognizer_id, normalization_id))):
        raise ValueError("identify the condition, recognizer, and normalization profile")
    if (type(trials) not in (tuple, list) or len(trials) > MAX_TRIALS
            or any(type(trial) is not TranscriptTrial for trial in trials)):
        raise ValueError(f"supply at most {MAX_TRIALS} transcript trials")
    trials = tuple(trials)
    if len({trial.utterance_id for trial in trials}) != len(trials):
        raise ValueError("utterance IDs must be unique within one condition")
    cells = sum((len(trial.reference) + 1) * (len(trial.hypothesis) + 1)
                for trial in trials if trial.hypothesis is not None)
    if cells > MAX_ALIGNMENT_CELLS:
        raise ValueError("the condition exceeds the alignment work limit")

    rows = tuple(ScoredUtterance(
        trial, _word_counts(trial.reference, trial.hypothesis) if trial.hypothesis is not None else None,
    ) for trial in trials)
    scored = tuple(row.counts for row in rows if row.counts is not None)
    counts = WordCounts(
        sum(row.hits for row in scored),
        sum(row.substitutions for row in scored),
        sum(row.deletions for row in scored),
        sum(row.insertions for row in scored),
    )
    return RecognizerScore(condition_id, recognizer_id, normalization_id, rows, counts)


@dataclass(frozen=True)
class EnvelopeTrack:
    utterance_id: str
    grid: FeatureGrid
    channel_id: str
    frames: tuple[FeatureFrame, ...]

    def __post_init__(self) -> None:
        if not _is_label(self.utterance_id) or type(self.grid) is not FeatureGrid or len(self.grid.units) != 1:
            raise ValueError("identify the utterance and a single-component envelope grid")
        if not _is_label(self.channel_id) or self.channel_id not in self.grid.epoch.channel_ids:
            raise ValueError("the envelope channel must belong to its epoch")
        if (type(self.frames) not in (tuple, list) or len(self.frames) > MAX_FEATURE_FRAMES
                or any(type(frame) is not FeatureFrame or frame.grid != self.grid for frame in self.frames)):
            raise ValueError("supply bounded frames from the declared grid")
        frames = tuple(self.frames)
        if any(a.index >= b.index for a, b in zip(frames, frames[1:])):
            raise ValueError("envelope frame indices must increase strictly")
        if any(frame.values is not None and frame.values[0] < 0 for frame in frames):
            raise ValueError("envelope values must be nonnegative")
        object.__setattr__(self, "frames", frames)


@dataclass(frozen=True)
class EnvelopePair:
    reference_start_sample: int
    degraded_start_sample: int
    reference_frame: FeatureFrame | None
    degraded_frame: FeatureFrame | None

    @property
    def available(self) -> bool:
        return all(frame is not None and frame.values is not None
                   for frame in (self.reference_frame, self.degraded_frame))


@dataclass(frozen=True)
class EnvelopeCorrelation:
    reference: EnvelopeTrack
    degraded: EnvelopeTrack
    offset_samples: int
    alignment_id: str
    pairs: tuple[EnvelopePair, ...]
    status: EnvelopeStatus
    score: LagScore | None

    @property
    def available_pairs(self) -> int:
        return sum(pair.available for pair in self.pairs)


def _pairs(
    reference: EnvelopeTrack, degraded: EnvelopeTrack,
    first_reference_index: int, frame_count: int, offset_samples: int,
) -> tuple[EnvelopePair, ...]:
    left_grid, right_grid = reference.grid, degraded.grid
    first = left_grid.start_sample(first_reference_index)
    left_grid.start_sample(first_reference_index + frame_count - 1)
    if (first + offset_samples - right_grid.first_start_sample) % left_grid.hop_samples:
        raise ValueError("the signed sample map must land on the degraded frame grid")
    left = {frame.support.start_sample: frame for frame in reference.frames}
    right = {frame.support.start_sample: frame for frame in degraded.frames}
    starts = range(first, first + left_grid.hop_samples * frame_count, left_grid.hop_samples)
    return tuple(EnvelopePair(start, start + offset_samples, left.get(start), right.get(start + offset_samples))
                 for start in starts)


def correlate_envelopes(
    reference: EnvelopeTrack, degraded: EnvelopeTrack, *, alignment_id: str,
    offset_samples: int, first_reference_index: int, frame_count: int,
) -> EnvelopeCorrelation:
    """Check complete paired support before measuring correlation at a supplied offset."""
    if type(reference) is not EnvelopeTrack or type(degraded) is not EnvelopeTrack:
        raise ValueError("supply two envelope tracks")
    if reference.utterance_id != degraded.utterance_id:
        raise ValueError("pair the same utterance")
    if not _is_label(alignment_id):
        raise ValueError("identify the alignment evidence")
    _check_integer(offset_samples, "signed sample offset", -MAX_SAMPLE_INDEX, MAX_SAMPLE_INDEX)
    _check_integer(frame_count, "requested frame count", 1, MAX_FEATURE_FRAMES)
    left, right = reference.grid, degraded.grid
    if _clock(left.epoch) != _clock(right.epoch):
        raise ValueError("map both tracks onto one sample-clock epoch before pairing")
    if ((left.window_samples, left.hop_samples, left.feature_profile, left.units)
            != (right.window_samples, right.hop_samples, right.feature_profile, right.units)):
        raise ValueError("pair envelopes with the same window, hop, feature profile, and units")

    pairs = _pairs(reference, degraded, first_reference_index, frame_count, offset_samples)
    score = None
    if not all(pair.available for pair in pairs):
        status = "incomplete_support"
    elif frame_count < PEARSON.minimum_pairs:
        status = "insufficient_pairs"
    else:
        x = tuple(pair.reference_frame.values[0] for pair in pairs)
        y = tuple(pair.degraded_frame.values[0] for pair in pairs)
        score, _, _, eligibility = _score_lag(
            PEARSON, frame_count, sum(a * b for a, b in zip(x, y, strict=True)),
            sum(x), sum(y), sum(a * a for a in x), sum(b * b for b in y),
        )
        status = "measured" if eligibility == "eligible" else "zero_variance"
    return EnvelopeCorrelation(reference, degraded, offset_samples, alignment_id, pairs, status, score)


@dataclass(frozen=True)
class ModulationTransfer:
    modulation_hz: Fraction
    time_constant_seconds: Fraction
    sample_rate_hz: Fraction
    speech_power: Fraction
    noise_power: Fraction
    finite_terms: int | None
    continuous_magnitude: float
    discrete_magnitude: float
    finite_magnitude: float | None
    omitted_mass: float | None

    @property
    def speech_power_fraction(self) -> Fraction:
        return self.speech_power / (self.speech_power + self.noise_power)

    @property
    def relative_continuous_magnitude(self) -> float:
        return self.continuous_magnitude * self.speech_power_fraction

    @property
    def relative_discrete_magnitude(self) -> float:
        return self.discrete_magnitude * self.speech_power_fraction


def _norm(real: Fraction, imag: Fraction) -> Fraction:
    scale = max(abs(real), abs(imag))
    if not scale:
        return Fraction(0)
    return scale * Fraction(hypot(float(real / scale), float(imag / scale)))


def _decay_gap_and_norm(decay: Fraction, turns: Fraction) -> tuple[Fraction, Fraction]:
    """Return 1 - a and |1 - a exp(-j omega)| without subtracting near-equal floats."""
    # At this exponent both exp(-decay) and its square root round to zero.
    exponent = float(min(decay, 1600))
    gap = decay if decay <= SMALL_ARGUMENT else Fraction(-expm1(-exponent))
    angle = PI * abs(turns - round(turns))
    sine = angle if angle <= SMALL_ARGUMENT else Fraction(sin(float(angle)))
    quadrature = 2 * Fraction(exp(-exponent / 2)) * sine
    return gap, _norm(gap, quadrature)


def single_band_modulation(
    *, modulation_hz: Scalar, time_constant_seconds: Scalar, sample_rate_hz: Scalar,
    speech_power: Scalar = 1, noise_power: Scalar = 0, finite_terms: int | None = None,
) -> ModulationTransfer:
    """Compute a normalized exponential intensity-kernel probe."""
    frequency = _scalar(modulation_hz, "modulation frequency")
    period = _scalar(time_constant_seconds, "time constant")
    rate = _scalar(sample_rate_hz, "envelope sample rate")
    speech = _scalar(speech_power, "speech band power")
    noise = _scalar(noise_power, "noise band power")
    if period <= 0 or rate <= 0 or not 0 <= 2 * frequency <= rate:
        raise ValueError("use a positive time constant and rate, with modulation from DC through Nyquist")
    if speech <= 0 or noise < 0:
        raise ValueError("speech band power must be positive and noise power nonnegative")
    if finite_terms is not None:
        _check_integer(finite_terms, "number of kernel weights", 1, MAX_SAMPLE_INDEX)

    continuous = 1 / _norm(Fraction(1), 2 * PI * frequency * period)
    decay = 1 / (rate * period)
    turns = frequency / rate
    gap, denominator = _decay_gap_and_norm(decay, turns)
    discrete = gap / denominator
    finite = omitted = None
    if finite_terms is not None:
        tail_decay = decay * finite_terms
        _, tail_factor = _decay_gap_and_norm(tail_decay, turns * finite_terms)
        finite = float(discrete * tail_factor)
        omitted = exp(-float(min(tail_decay, 1600)))
    return ModulationTransfer(frequency, period, rate, speech, noise, finite_terms,
                              float(continuous), float(discrete), finite, omitted)
