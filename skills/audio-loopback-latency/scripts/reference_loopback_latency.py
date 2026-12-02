"""Measure clocked probe returns and fit a separate trend across paired counters."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
from typing import Literal

from reference_cross_correlation import (
    CrossCorrelation, LagMeasurement, LagProfile, PeakRule, correlate_captures,
)
from reference_oscilloscope import CaptureWindow, _is_label
from reference_timebase import SampleRate


Interval = tuple[int, int]
Scalar = int | float | Fraction
PathKind = Literal["software", "electrical", "acoustic"]
ArrivalStatus = Literal["incomplete_support", "no_qualified_arrival", "measured"]
MAX_COUNTER_PAIRS = 1_024


def _exact(value: Scalar, label: str) -> Fraction:
    if type(value) not in (int, float, Fraction) or (type(value) is float and not isfinite(value)):
        raise ValueError(f"{label} must be a finite real value")
    return Fraction(value)


@dataclass(frozen=True)
class LoopbackPath:
    path_id: str
    kind: PathKind
    send_tap: str
    send_channel: str
    return_tap: str
    return_channel: str

    def __post_init__(self) -> None:
        if not all(map(_is_label, (self.path_id, self.send_tap, self.send_channel,
                                   self.return_tap, self.return_channel))):
            raise ValueError("identify the loopback path and both taps and channels")
        if type(self.kind) is not str or self.kind not in ("software", "electrical", "acoustic"):
            raise ValueError("declare a software, electrical, or acoustic path")


@dataclass(frozen=True)
class ArrivalRule:
    minimum_product: Scalar
    minimum_squared_cosine: Scalar
    peak_rule: PeakRule = "positive"
    reference_power_floor: Scalar = 0
    return_power_floor: Scalar = 0

    def __post_init__(self) -> None:
        for name in ("minimum_product", "minimum_squared_cosine", "reference_power_floor", "return_power_floor"):
            value = _exact(getattr(self, name), name)
            if value < 0:
                raise ValueError("arrival gates must be nonnegative")
            object.__setattr__(self, name, value)
        if self.minimum_squared_cosine > 1:
            raise ValueError("the squared cosine threshold must be at most one")
        if type(self.peak_rule) is not str or self.peak_rule not in ("positive", "absolute"):
            raise ValueError("use the positive or absolute peak rule")


@dataclass(frozen=True)
class ReturnMatch:
    observation: LagMeasurement
    return_marker_sample: int
    squared_cosine: Fraction
    strength: Fraction


@dataclass(frozen=True)
class ArrivalPeak:
    matches: tuple[ReturnMatch, ...]
    on_search_edge: bool
    on_support_edge: bool

    @property
    def delay_bounds(self) -> Interval:
        return self.matches[0].observation.delay_samples, self.matches[-1].observation.delay_samples

    @property
    def strength(self) -> Fraction:
        return self.matches[0].strength


@dataclass(frozen=True)
class LoopbackResult:
    path: LoopbackPath
    rule: ArrivalRule
    send_marker_sample: int
    correlation: CrossCorrelation
    supported_delay_bounds: Interval | None
    peaks: tuple[ArrivalPeak, ...]

    @property
    def status(self) -> ArrivalStatus:
        if self.supported_delay_bounds != self.correlation.profile.delay_bounds:
            return "incomplete_support"
        return "measured" if self.peaks else "no_qualified_arrival"

    @property
    def first(self) -> ArrivalPeak | None:
        return self.peaks[0] if self.status == "measured" else None

    @property
    def strongest(self) -> tuple[ArrivalPeak, ...]:
        if self.status != "measured":
            return ()
        best = max(peak.strength for peak in self.peaks)
        return tuple(peak for peak in self.peaks if peak.strength == best)


def _qualified(
    rows: tuple[LagMeasurement, ...], marker: int, rule: ArrivalRule,
) -> tuple[ReturnMatch, ...]:
    matches = []
    for row in rows:
        if row.eligibility != "eligible":
            continue
        strength = row.raw_sum if rule.peak_rule == "positive" else abs(row.raw_sum)
        if strength <= 0 or strength < rule.minimum_product:
            continue
        pair_energy = row.pair_count**2 * row.reference_power * row.measurement_power
        squared_cosine = row.raw_sum**2 / pair_energy
        if squared_cosine >= rule.minimum_squared_cosine:
            matches.append(ReturnMatch(row, marker + row.delay_samples, squared_cosine, strength))
    return tuple(matches)


def _adjacent(first: ReturnMatch, second: ReturnMatch) -> bool:
    return first.observation.delay_samples + 1 == second.observation.delay_samples


def _peaks(matches: tuple[ReturnMatch, ...], requested: Interval, supported: Interval) -> tuple[ArrivalPeak, ...]:
    # Consecutive equal scores form one peak when both adjacent scores are lower or missing.
    plateaus: list[list[ReturnMatch]] = []
    for match in matches:
        if (plateaus and _adjacent(plateaus[-1][-1], match) and plateaus[-1][-1].strength == match.strength):
            plateaus[-1].append(match)
        else:
            plateaus.append([match])

    peaks = []
    for index, plateau in enumerate(plateaus):
        first, last = plateau[0], plateau[-1]
        if index:
            before = plateaus[index - 1][-1]
            if _adjacent(before, first) and before.strength > first.strength:
                continue
        if index + 1 < len(plateaus):
            after = plateaus[index + 1][0]
            if _adjacent(last, after) and after.strength > last.strength:
                continue
        ends = first.observation.delay_samples, last.observation.delay_samples
        peaks.append(ArrivalPeak(tuple(plateau), any(edge in requested for edge in ends),
                                any(edge in supported for edge in ends)))
    return tuple(peaks)


def measure_loopback(
    reference: CaptureWindow, returned: CaptureWindow, *, path: LoopbackPath,
    send_marker_sample: int, delay_bounds: Interval, rule: ArrivalRule,
) -> LoopbackResult:
    """Find the first and strongest qualified probe returns over fixed support."""
    if type(reference) is not CaptureWindow or type(returned) is not CaptureWindow:
        raise ValueError("provide the realized probe and return captures")
    if type(path) is not LoopbackPath or type(rule) is not ArrivalRule:
        raise ValueError("provide a loopback path and arrival rule")
    if reference.epoch.tap_id != path.send_tap or returned.epoch.tap_id != path.return_tap:
        raise ValueError("the capture taps must match the declared path")
    if (type(send_marker_sample) is not int
            or not reference.start_sample <= send_marker_sample < reference.end_sample_exclusive):
        raise ValueError("the send marker must be a frame in the observed probe interval")

    profile = LagProfile(delay_bounds, reference.frame_count, "raw", rule.peak_rule,
                         rule.reference_power_floor, rule.return_power_floor)
    correlation = correlate_captures(reference, returned, profile, reference_channel=path.send_channel,
                                     measurement_channel=path.return_channel)
    supported = tuple(row for row in correlation.curve if row.pair_count == reference.frame_count)
    if not supported:
        return LoopbackResult(path, rule, send_marker_sample, correlation, None, ())
    bounds = supported[0].delay_samples, supported[-1].delay_samples
    matches = _qualified(supported, send_marker_sample, rule)
    return LoopbackResult(path, rule, send_marker_sample, correlation, bounds,
                          _peaks(matches, delay_bounds, bounds))


@dataclass(frozen=True)
class CounterEpoch:
    clock_domain: str
    epoch_id: str
    nominal_rate: SampleRate

    def __post_init__(self) -> None:
        if not _is_label(self.clock_domain) or not _is_label(self.epoch_id):
            raise ValueError("identify the counter clock and epoch")
        if type(self.nominal_rate) is not SampleRate:
            raise ValueError("declare the nominal SampleRate for each counter")
        hz = self.nominal_rate.hz
        object.__setattr__(self, "nominal_rate", SampleRate(hz.numerator, hz.denominator))


@dataclass(frozen=True)
class CounterPair:
    send: CounterEpoch
    returned: CounterEpoch
    send_sample: int
    return_sample: int

    def __post_init__(self) -> None:
        if type(self.send) is not CounterEpoch or type(self.returned) is not CounterEpoch:
            raise ValueError("identify the epochs of both paired counters")
        if any(type(value) is not int or value < 0 for value in (self.send_sample, self.return_sample)):
            raise ValueError("counter positions must be nonnegative integer frames")


@dataclass(frozen=True)
class CounterTrend:
    pairs: tuple[CounterPair, ...]
    slope: Fraction
    intercept_input_frames: Fraction
    residual_input_frames: tuple[Fraction, ...]

    @property
    def nominal_rate_ratio(self) -> Fraction:
        first = self.pairs[0]
        return first.returned.nominal_rate.hz / first.send.nominal_rate.hz

    @property
    def relative_slope_ppm(self) -> Fraction:
        return (self.slope / self.nominal_rate_ratio - 1) * 1_000_000


def fit_counter_trend(pairs: tuple[CounterPair, ...]) -> CounterTrend:
    """Fit input frame counts to output counts within one pair of counter epochs."""
    if (type(pairs) is not tuple or not 2 <= len(pairs) <= MAX_COUNTER_PAIRS
            or any(type(pair) is not CounterPair for pair in pairs)):
        raise ValueError("supply two to 1024 ordered counter pairs")
    first = pairs[0]
    if any(pair.send != first.send or pair.returned != first.returned for pair in pairs):
        raise ValueError("each counter must use one clock, epoch, and nominal rate throughout the fit")
    if any(a.send_sample >= b.send_sample or a.return_sample >= b.return_sample for a, b in zip(pairs, pairs[1:])):
        raise ValueError("both counters must advance strictly within their epochs")
    mean_send = Fraction(sum(pair.send_sample for pair in pairs), len(pairs))
    mean_return = Fraction(sum(pair.return_sample for pair in pairs), len(pairs))
    centered_sends = tuple(pair.send_sample - mean_send for pair in pairs)
    centered_returns = tuple(pair.return_sample - mean_return for pair in pairs)
    slope = sum(x * y for x, y in zip(centered_sends, centered_returns)) / sum(x**2 for x in centered_sends)
    intercept = mean_return - slope * mean_send
    residuals = tuple(y - slope * x for x, y in zip(centered_sends, centered_returns))
    return CounterTrend(pairs, slope, intercept, residuals)
