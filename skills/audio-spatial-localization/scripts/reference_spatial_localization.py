"""Fit measured pair delays to a finite set of acoustic source candidates."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Context, Decimal, MAX_EMAX, MIN_EMIN, localcontext
from fractions import Fraction
from math import isfinite, isqrt
from typing import Literal

from reference_cross_correlation import (
    CrossCorrelation, LagMeasurement, LagProfile, PeakRule, correlate_captures,
)
from reference_oscilloscope import MAX_CHANNELS, CaptureWindow, ScopeEpoch, _is_label


Scalar = int | float | Fraction
Coordinates = tuple[Scalar, Scalar]
Interval = tuple[int, int]
PairStatus = Literal["qualified", "missing_channel", "empty_search", "no_qualified_lag"]
LocalizationStatus = Literal[
    "insufficient_pair_evidence", "no_supported_candidate", "single_supported_candidate", "ambiguous",
]
MAX_CANDIDATES = 1_024
MAX_CORRELATION_TERMS = 1_048_576
MAX_FIT_TERMS = 262_144
DISPLAY_CONTEXT = Context(prec=34, Emax=MAX_EMAX, Emin=MIN_EMIN)


def _exact(value: Scalar, label: str) -> Fraction:
    if type(value) not in (int, float, Fraction) or (type(value) is float and not isfinite(value)):
        raise ValueError(f"{label} must be a finite real value")
    return Fraction(value)


def _coordinates(value: Coordinates) -> tuple[Fraction, Fraction]:
    if type(value) is not tuple or len(value) != 2:
        raise ValueError("provide two coordinates on the declared plane")
    return _exact(value[0], "x coordinate"), _exact(value[1], "y coordinate")


def _squared_distance(a: Coordinates, b: Coordinates) -> Fraction:
    return (a[0] - b[0])**2 + (a[1] - b[1])**2


@dataclass(frozen=True)
class Receiver:
    channel_id: str
    position_m: Coordinates
    latency_samples: Scalar = 0

    def __post_init__(self) -> None:
        if not _is_label(self.channel_id):
            raise ValueError("a receiver needs a channel label")
        object.__setattr__(self, "position_m", _coordinates(self.position_m))
        object.__setattr__(self, "latency_samples", _exact(self.latency_samples, "receiver latency"))


@dataclass(frozen=True)
class RequiredPair:
    reference_channel: str
    measurement_channel: str
    fit_tolerance_samples: Scalar
    search_margin_samples: Scalar = 0

    def __post_init__(self) -> None:
        if (not _is_label(self.reference_channel) or not _is_label(self.measurement_channel)
                or self.reference_channel == self.measurement_channel):
            raise ValueError("a pair requires two distinct receiver channels")
        for field in ("fit_tolerance_samples", "search_margin_samples"):
            value = _exact(getattr(self, field), field)
            if value < 0:
                raise ValueError("pair margins and tolerances must be nonnegative")
            object.__setattr__(self, field, value)


@dataclass(frozen=True)
class LocalizationProfile:
    receivers: tuple[Receiver, ...]
    required_pairs: tuple[RequiredPair, ...]
    sound_speed_m_s: Scalar
    minimum_pairs: int
    power_floor: Scalar = 0
    minimum_squared_cosine: Scalar = 0
    squared_cosine_slack: Scalar = 0
    peak_rule: PeakRule = "positive"

    def __post_init__(self) -> None:
        if (type(self.receivers) is not tuple or not 2 <= len(self.receivers) <= MAX_CHANNELS
                or any(type(item) is not Receiver for item in self.receivers)):
            raise ValueError("declare two to eight receivers")
        by_channel = {item.channel_id: item for item in self.receivers}
        if len(by_channel) != len(self.receivers):
            raise ValueError("receiver channel labels must be unique")
        pair_limit = len(self.receivers) * (len(self.receivers) - 1) // 2
        if (type(self.required_pairs) is not tuple or not 1 <= len(self.required_pairs) <= pair_limit
                or any(type(pair) is not RequiredPair for pair in self.required_pairs)):
            raise ValueError("declare a bounded nonempty set of required pairs")
        seen = set()
        for pair in self.required_pairs:
            first, second = pair.reference_channel, pair.measurement_channel
            key = frozenset((first, second))
            if first not in by_channel or second not in by_channel or key in seen:
                raise ValueError("each required pair must identify two declared receivers once")
            if by_channel[first].position_m == by_channel[second].position_m:
                raise ValueError("a required pair must have positive receiver spacing")
            seen.add(key)

        speed = _exact(self.sound_speed_m_s, "sound speed")
        floor = _exact(self.power_floor, "power floor")
        minimum = _exact(self.minimum_squared_cosine, "minimum squared cosine")
        slack = _exact(self.squared_cosine_slack, "squared cosine slack")
        if speed <= 0 or floor < 0 or not 0 <= minimum <= 1 or not 0 <= slack <= 1:
            raise ValueError("invalid sound speed, power floor, or squared cosine limits")
        if type(self.minimum_pairs) is not int or self.minimum_pairs < 1:
            raise ValueError("minimum sample pair count must be a positive integer")
        if type(self.peak_rule) is not str or self.peak_rule not in ("positive", "absolute"):
            raise ValueError("invalid peak rule")
        object.__setattr__(self, "sound_speed_m_s", speed)
        object.__setattr__(self, "power_floor", floor)
        object.__setattr__(self, "minimum_squared_cosine", minimum)
        object.__setattr__(self, "squared_cosine_slack", slack)


@dataclass(frozen=True)
class SourcePosition:
    position_m: Coordinates

    def __post_init__(self) -> None:
        object.__setattr__(self, "position_m", _coordinates(self.position_m))


@dataclass(frozen=True)
class SourceDirection:
    toward_source: Coordinates

    def __post_init__(self) -> None:
        x, y = _coordinates(self.toward_source)
        scale = max(abs(x), abs(y))
        if scale == 0:
            raise ValueError("a direction vector must be nonzero")
        object.__setattr__(self, "toward_source", (x / scale, y / scale))


SourceCandidate = SourcePosition | SourceDirection


def _sign(value: Fraction) -> int:
    return (value > 0) - (value < 0)


def _compare_difference_of_roots(positive: Fraction, negative: Fraction, target: Fraction) -> int:
    if target < 0:
        return -_compare_difference_of_roots(negative, positive, -target)
    if target == 0:
        return _sign(positive - negative)
    # Compare sqrt(positive) with sqrt(negative) + target before the second squaring.
    remainder = positive - negative - target**2
    if remainder < 0:
        return -1
    return _sign(remainder**2 - 4 * target**2 * negative)


def _decimal(value: Fraction) -> Decimal:
    return Decimal(value.numerator) / Decimal(value.denominator)


@dataclass(frozen=True)
class LagProjection:
    """A signed sample delay stored as the difference of two square roots."""

    positive_square: Fraction
    negative_square: Fraction

    def compare(self, target_samples: Scalar) -> int:
        return _compare_difference_of_roots(
            self.positive_square, self.negative_square, _exact(target_samples, "delay target"),
        )

    @property
    def approximate_samples(self) -> Decimal:
        if self.positive_square == self.negative_square:
            return Decimal(0)
        with localcontext(DISPLAY_CONTEXT):
            length_sum = _decimal(self.positive_square).sqrt() + _decimal(self.negative_square).sqrt()
            return _decimal(self.positive_square - self.negative_square) / length_sum

    def approximate_absolute_difference(self, target: Fraction) -> Decimal:
        if target == 0:
            return abs(self.approximate_samples)
        positive, negative = self.positive_square, self.negative_square
        if target < 0:
            positive, negative, target = negative, positive, -target
        remainder = positive - negative - target**2
        with localcontext(DISPLAY_CONTEXT):
            center = _decimal(target)
            negative_root = _decimal(negative).sqrt()
            offset = 2 * center * negative_root
            # Rationalize both subtractions before rounding near a matched lag.
            if remainder > 0 and negative:
                numerator = _decimal(remainder**2 - 4 * target**2 * negative) / (_decimal(remainder) + offset)
            else:
                numerator = _decimal(remainder) - offset
            return abs(numerator) / (_decimal(positive).sqrt() + negative_root + center)


@dataclass(frozen=True)
class LagHypothesis:
    observation: LagMeasurement
    corrected_samples: Fraction
    within_nominal_bound: bool
    on_search_edge: bool


@dataclass(frozen=True)
class PairEvidence:
    pair: RequiredPair
    calibration_difference_samples: Fraction
    nominal_bound_squared_samples: Fraction
    raw_search_bounds: Interval | None
    status: PairStatus
    correlation: CrossCorrelation | None = None
    hypotheses: tuple[LagHypothesis, ...] = ()


@dataclass(frozen=True)
class PairFit:
    pair: RequiredPair
    projection: LagProjection
    nearest: tuple[LagHypothesis, ...]
    matches: tuple[LagHypothesis, ...]

    @property
    def approximate_minimum_residual_samples(self) -> Decimal | None:
        if not self.nearest:
            return None
        return self.projection.approximate_absolute_difference(self.nearest[0].corrected_samples)


@dataclass(frozen=True)
class CandidateFit:
    candidate: SourceCandidate
    pairs: tuple[PairFit, ...]

    @property
    def supported(self) -> bool:
        return all(item.matches for item in self.pairs)


@dataclass(frozen=True)
class LocalizationResult:
    profile: LocalizationProfile
    epoch: ScopeEpoch
    capture_interval: Interval
    reference_interval: Interval
    evidence: tuple[PairEvidence, ...]
    candidates: tuple[CandidateFit, ...]

    @property
    def supported(self) -> tuple[CandidateFit, ...]:
        return tuple(item for item in self.candidates if item.supported)

    @property
    def status(self) -> LocalizationStatus:
        if any(item.status != "qualified" for item in self.evidence):
            return "insufficient_pair_evidence"
        count = len(self.supported)
        if count == 0:
            return "no_supported_candidate"
        return "single_supported_candidate" if count == 1 else "ambiguous"


def _floor_plus_root(shift: Fraction, square: Fraction) -> int:
    base = shift // 1 + isqrt(square // 1)
    # The fractional parts of the two terms can add at most one integer.
    return base + int((base + 1 - shift)**2 <= square)


def _raw_bounds(offset: Fraction, square: Fraction, margin: Fraction) -> Interval | None:
    low = -_floor_plus_root(margin - offset, square)
    high = _floor_plus_root(margin + offset, square)
    return (low, high) if low <= high else None


def _reference_window(capture: CaptureWindow, bounds: Interval | None) -> CaptureWindow:
    if bounds is None:
        return capture
    if (type(bounds) is not tuple or len(bounds) != 2 or any(type(edge) is not int for edge in bounds)
            or not capture.start_sample <= bounds[0] < bounds[1] <= capture.end_sample_exclusive):
        raise ValueError("the reference interval must lie inside the observed capture")
    start, end = (edge - capture.start_sample for edge in bounds)
    return CaptureWindow(capture.epoch, bounds[0], tuple(plane[start:end] for plane in capture.planes))


def _pair_geometry(
    pair: RequiredPair, first: Receiver, second: Receiver, samples_per_m: Fraction,
) -> tuple[Fraction, Fraction, Interval | None]:
    offset = second.latency_samples - first.latency_samples
    square = samples_per_m**2 * _squared_distance(first.position_m, second.position_m)
    return offset, square, _raw_bounds(offset, square, pair.search_margin_samples)


def _measure(
    capture: CaptureWindow, reference: CaptureWindow, pair: RequiredPair,
    geometry: tuple[Fraction, Fraction, Interval | None], profile: LocalizationProfile,
) -> PairEvidence:
    offset, square, bounds = geometry
    if any(channel not in capture.epoch.channel_ids for channel in (pair.reference_channel, pair.measurement_channel)):
        return PairEvidence(pair, offset, square, bounds, "missing_channel")
    if bounds is None:
        return PairEvidence(pair, offset, square, bounds, "empty_search")
    result = correlate_captures(
        reference, capture, LagProfile(bounds, profile.minimum_pairs, "cosine", profile.peak_rule,
                                      profile.power_floor, profile.power_floor),
        reference_channel=pair.reference_channel, measurement_channel=pair.measurement_channel,
    )
    hypotheses = []
    if result.peaks:
        best = abs(result.peaks[0].score.rank_value)
        threshold = max(profile.minimum_squared_cosine, best - profile.squared_cosine_slack)
        for row in result.curve:
            if row.eligibility != "eligible" or row.score is None:
                continue
            strength = row.score.rank_value if profile.peak_rule == "positive" else abs(row.score.rank_value)
            if strength > 0 and strength >= threshold:
                corrected = row.delay_samples - offset
                hypotheses.append(LagHypothesis(row, corrected, corrected**2 <= square,
                                               row.delay_samples in result.evaluated_delay_bounds))
    status = "qualified" if hypotheses else ("no_qualified_lag" if result.curve else "empty_search")
    return PairEvidence(pair, offset, square, bounds, status, result, tuple(hypotheses))


def _project(
    candidate: SourceCandidate, first: Receiver, second: Receiver, samples_per_m: Fraction,
) -> LagProjection:
    if type(candidate) is SourcePosition:
        a = _squared_distance(candidate.position_m, first.position_m)
        b = _squared_distance(candidate.position_m, second.position_m)
        return LagProjection(b * samples_per_m**2, a * samples_per_m**2)
    x, y = candidate.toward_source
    dx = second.position_m[0] - first.position_m[0]
    dy = second.position_m[1] - first.position_m[1]
    numerator = -(dx * x + dy * y) * samples_per_m
    square = numerator**2 / (x**2 + y**2)
    return LagProjection(Fraction(0), square) if numerator < 0 else LagProjection(square, Fraction(0))


def _nearest(projection: LagProjection, hypotheses: tuple[LagHypothesis, ...]) -> tuple[LagHypothesis, ...]:
    for left, right in zip(hypotheses, hypotheses[1:]):
        midpoint = (left.corrected_samples + right.corrected_samples) / 2
        comparison = projection.compare(midpoint)
        if comparison < 0:
            return (left,)
        if comparison == 0:
            return left, right
    return hypotheses[-1:]


def _fit_pair(projection: LagProjection, evidence: PairEvidence) -> PairFit:
    tolerance = evidence.pair.fit_tolerance_samples
    matches = tuple(item for item in evidence.hypotheses
                    if projection.compare(item.corrected_samples - tolerance) >= 0
                    and projection.compare(item.corrected_samples + tolerance) <= 0)
    return PairFit(evidence.pair, projection, _nearest(projection, evidence.hypotheses), matches)


def localize_sources(
    capture: CaptureWindow, candidates: tuple[SourceCandidate, ...], *,
    profile: LocalizationProfile, reference_interval: Interval | None = None,
) -> LocalizationResult:
    """Return every supported candidate on one declared plane and one clock."""
    if type(capture) is not CaptureWindow or type(profile) is not LocalizationProfile:
        raise ValueError("localization requires one capture and a localization profile")
    if type(candidates) is not tuple or not 1 <= len(candidates) <= MAX_CANDIDATES:
        raise ValueError("supply a bounded nonempty candidate set")
    model = type(candidates[0])
    if (model not in (SourcePosition, SourceDirection) or any(type(item) is not model for item in candidates)
            or len(set(candidates)) != len(candidates)):
        raise ValueError("use distinct candidates from one propagation model")

    reference = _reference_window(capture, reference_interval)
    scale = capture.epoch.rate_hz / profile.sound_speed_m_s
    receivers = {item.channel_id: item for item in profile.receivers}
    paths = tuple((pair, receivers[pair.reference_channel], receivers[pair.measurement_channel])
                  for pair in profile.required_pairs)
    geometry = tuple(_pair_geometry(pair, first, second, scale) for pair, first, second in paths)
    first_feasible = capture.start_sample - reference.end_sample_exclusive + 1
    last_feasible = capture.end_sample_exclusive - 1 - reference.start_sample
    lag_count = sum(max(0, min(bounds[1], last_feasible) - max(bounds[0], first_feasible) + 1)
                    for (pair, _, _), (_, _, bounds) in zip(paths, geometry)
                    if bounds is not None and pair.reference_channel in capture.epoch.channel_ids
                    and pair.measurement_channel in capture.epoch.channel_ids)
    if reference.frame_count * lag_count > MAX_CORRELATION_TERMS:
        raise ValueError("the requested correlation exceeds the offline work limit")
    evidence = tuple(_measure(capture, reference, pair, grid, profile)
                     for pair, grid in zip(profile.required_pairs, geometry))
    if len(candidates) * sum(max(1, len(item.hypotheses)) for item in evidence) > MAX_FIT_TERMS:
        raise ValueError("the requested fit exceeds the offline work limit")
    fits = tuple(CandidateFit(candidate, tuple(
        _fit_pair(_project(candidate, first, second, scale), item)
        for (_, first, second), item in zip(paths, evidence)
    )) for candidate in candidates)
    return LocalizationResult(profile, capture.epoch, (capture.start_sample, capture.end_sample_exclusive),
                              (reference.start_sample, reference.end_sample_exclusive), evidence, fits)
