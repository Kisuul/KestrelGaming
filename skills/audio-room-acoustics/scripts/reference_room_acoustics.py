"""Decay and energy splits for one observed, band-filtered room response."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import ceil, fsum, isfinite, isqrt, log, log10, log1p, sqrt
from typing import Literal, Union

from reference_oscilloscope import CaptureWindow, MAX_SAMPLE_INDEX, ScopeEpoch, _check_integer, _is_label


MAX_RESPONSE_FRAMES = 2**20
DECAY_RANGES = (("EDT", 0, -10), ("T20", -5, -25), ("T30", -5, -35))
DECAY_EDGES = (0, -5, -10, -25, -35)
CUTOFFS = (Fraction(1, 20), Fraction(2, 25))
POWER_DB_FACTOR = 10 / log(10)
LOG10_TWO = log10(2)
Scalar = Union[int, float, Fraction]
FitStatus = Literal[
    "qualified", "zero_energy", "range_unavailable", "insufficient_fit_points",
    "nondecaying", "unqualified_tail", "insufficient_usable_range", "noise_limited",
]
SplitStatus = Literal[
    "qualified", "insufficient_late_support", "unqualified_tail", "noise_limited",
    "zero_total_energy", "zero_early_energy", "zero_late_energy",
]


def _exact(value: Scalar, label: str) -> Fraction:
    if type(value) not in (int, float, Fraction) or (type(value) is float and not isfinite(value)):
        raise ValueError(f"{label} must be a finite real value")
    return Fraction(value)


@dataclass(frozen=True)
class RoomPath:
    """Identifiers for the geometry, room condition, and filter of one response."""

    source_setup: str
    receiver_setup: str
    room_condition: str
    filter_id: str
    band_hz: tuple[Scalar, Scalar]

    def __post_init__(self) -> None:
        if not all(map(_is_label, (self.source_setup, self.receiver_setup, self.room_condition, self.filter_id))):
            raise ValueError("source, receiver, room condition, and filter require labels")
        if type(self.band_hz) is not tuple or len(self.band_hz) != 2:
            raise ValueError("the band requires a lower and an upper frequency")
        low, high = (_exact(edge, "band frequency") for edge in self.band_hz)
        if not 0 < low < high:
            raise ValueError("band frequencies must be positive and ordered")
        object.__setattr__(self, "band_hz", (low, high))


@dataclass(frozen=True)
class NoiseFloor:
    """Mean squared band noise and the required signal-to-noise power ratio."""

    mean_square: Scalar
    minimum_signal_to_noise_ratio: Scalar
    evidence: str

    def __post_init__(self) -> None:
        power = _exact(self.mean_square, "noise mean square")
        ratio = _exact(self.minimum_signal_to_noise_ratio, "signal-to-noise ratio")
        if power < 0 or ratio <= 0 or not _is_label(self.evidence):
            raise ValueError("provide nonnegative noise power, a positive ratio, and noise evidence")
        object.__setattr__(self, "mean_square", power)
        object.__setattr__(self, "minimum_signal_to_noise_ratio", ratio)


@dataclass(frozen=True)
class RoomProfile:
    arrival_sample: int
    integration_end_exclusive: int
    arrival_evidence: str
    tail_evidence: str
    tail_qualified: bool
    usable_decay_end_exclusive: int | None = None
    noise: NoiseFloor | None = None

    def __post_init__(self) -> None:
        _check_integer(self.arrival_sample, "arrival sample", 0, MAX_SAMPLE_INDEX)
        _check_integer(self.integration_end_exclusive, "integration end", self.arrival_sample + 1, MAX_SAMPLE_INDEX)
        _check_integer(self.integration_end_exclusive - self.arrival_sample, "response length", 1, MAX_RESPONSE_FRAMES)
        if self.usable_decay_end_exclusive is not None:
            _check_integer(self.usable_decay_end_exclusive, "usable decay end",
                           self.arrival_sample, self.integration_end_exclusive)
        if not _is_label(self.arrival_evidence) or not _is_label(self.tail_evidence):
            raise ValueError("arrival and tail evidence are required")
        if type(self.tail_qualified) is not bool:
            raise ValueError("declare the tail qualification")
        if self.noise is not None and type(self.noise) is not NoiseFloor:
            raise ValueError("noise must be a NoiseFloor")


@dataclass(frozen=True)
class DecayFit:
    metric: str
    level_bounds_db: tuple[int, int]
    status: FitStatus
    fit_interval: tuple[int, int] | None = None
    point_count: int = 0
    fitted_levels_db: tuple[float, float] | None = None
    slope_db_per_second: Fraction | None = None
    rms_residual_db: float | None = None
    diagnostic_seconds: Fraction | None = None

    @property
    def seconds(self) -> Fraction | None:
        return self.diagnostic_seconds if self.status == "qualified" else None


@dataclass(frozen=True)
class EnergySplit:
    cutoff_seconds: Fraction
    first_late_sample: int
    status: SplitStatus
    early_energy: Fraction
    late_energy: Fraction | None
    clarity_db: float | None = None
    early_fraction: Fraction | None = None


@dataclass(frozen=True)
class RoomAcoustics:
    path: RoomPath
    epoch: ScopeEpoch
    channel: str
    observed_interval: tuple[int, int]
    profile: RoomProfile
    energy_sum: Fraction
    decay_db: tuple[float | None, ...]
    edt: DecayFit
    t20: DecayFit
    t30: DecayFit
    at_50_ms: EnergySplit
    at_80_ms: EnergySplit


def _read_response(
    windows: tuple[CaptureWindow, ...] | list[CaptureWindow], channel: str, profile: RoomProfile,
) -> tuple[ScopeEpoch, tuple[int, int], list[int | float]]:
    if type(windows) not in (tuple, list) or not windows or type(windows[0]) is not CaptureWindow:
        raise ValueError("supply consecutive observed CaptureWindow blocks")
    first = windows[0]
    epoch = first.epoch
    if type(channel) is not str or channel not in epoch.channel_ids:
        raise ValueError("the selected channel must name a plane in the capture")
    plane_index = epoch.channel_ids.index(channel)
    next_sample = first.start_sample
    samples = []
    for window in windows:
        if type(window) is not CaptureWindow or window.epoch != epoch:
            raise ValueError("the response must use one capture epoch and sample clock")
        if window.start_sample != next_sample:
            raise ValueError("gap or overlap in the observed response")
        next_sample = window.end_sample_exclusive
        start = max(window.start_sample, profile.arrival_sample)
        stop = min(next_sample, profile.integration_end_exclusive)
        if start < stop:
            samples.extend(window.planes[plane_index][start - window.start_sample:stop - window.start_sample])
    if first.start_sample > profile.arrival_sample or next_sample < profile.integration_end_exclusive:
        raise ValueError("the capture must cover the arrival through the integration end")
    return epoch, (first.start_sample, next_sample), samples


def _squared_sample(value: int | float, scale: int) -> int:
    numerator, denominator = value.as_integer_ratio()
    return (numerator * (scale // denominator))**2


def _level_db(numerator: int, denominator: int) -> float:
    if denominator <= 2 * numerator <= 4 * denominator:
        return POWER_DB_FACTOR * log1p((numerator - denominator) / denominator)
    exponent = numerator.bit_length() - denominator.bit_length()
    if exponent < 0:
        mantissa = (numerator << -exponent) / denominator
    else:
        mantissa = numerator / (denominator << exponent)
    return 10 * (log10(mantissa) + exponent * LOG10_TWO)


def _passes_noise(energy: int, frames: int, scaled_floor: Fraction) -> bool:
    return energy * scaled_floor.denominator >= frames * scaled_floor.numerator


@dataclass(frozen=True)
class _DecayTrace:
    energy: int
    denominator: int
    levels: list[float | None]
    first_at_or_below: dict[int, tuple[int, int]]
    last_at_or_above: dict[int, int]
    tail_at_split: dict[int, int]
    scaled_noise_floor: Fraction
    noise_usable: bytearray | None


def _decay_trace(
    samples: list[int | float], offsets: tuple[int, int], noise: NoiseFloor | None,
) -> _DecayTrace:
    # The capture uses binary64 or integers, so each denominator is a power of two.
    scale = max(value.as_integer_ratio()[1] for value in samples)
    denominator = scale**2
    total = sum(_squared_sample(value, scale) for value in samples)
    # Squaring the relative energy makes each 5 dB boundary an integer comparison.
    total_squared = total**2
    edge_limits = {}
    for edge in DECAY_EDGES:
        divisor = 10**(-edge // 5)
        lower = isqrt(total_squared // divisor)
        upper = lower + (lower**2 * divisor != total_squared)
        edge_limits[edge] = lower, upper
    scaled_floor = Fraction(0)
    if noise is not None:
        scaled_floor = noise.mean_square * (1 + noise.minimum_signal_to_noise_ratio) * denominator
    noise_usable = bytearray(len(samples)) if scaled_floor else None

    levels = [None] * len(samples)
    first_at_or_below = {}
    last_at_or_above = {}
    tail_at_split = dict.fromkeys(offsets, 0)
    remaining = total
    # Subtract exact prefix energy from the total to obtain the reverse sums.
    for index, sample in enumerate(samples):
        if remaining == 0:
            break
        if index in tail_at_split:
            tail_at_split[index] = remaining
        levels[index] = _level_db(remaining, total)
        if noise_usable is not None:
            noise_usable[index] = _passes_noise(remaining, len(samples) - index, scaled_floor)
        for edge, (floor, ceiling) in edge_limits.items():
            if remaining <= floor and edge not in first_at_or_below:
                before = index if remaining == ceiling else index - 1
                first_at_or_below[edge] = (index, before)
            if remaining >= ceiling:
                last_at_or_above[edge] = index
        remaining -= _squared_sample(sample, scale)
    return _DecayTrace(total, denominator, levels, first_at_or_below, last_at_or_above,
                       tail_at_split, scaled_floor, noise_usable)


def _fit_status(
    trace: _DecayTrace, profile: RoomProfile, bracket_start: int, bracket_end: int,
) -> FitStatus:
    if not profile.tail_qualified:
        return "unqualified_tail"
    usable_end = profile.usable_decay_end_exclusive
    if usable_end is not None and profile.arrival_sample + bracket_end >= usable_end:
        return "insufficient_usable_range"
    if trace.noise_usable is not None and not all(trace.noise_usable[bracket_start:bracket_end + 1]):
        return "noise_limited"
    return "qualified"


def _fit(
    trace: _DecayTrace, metric: str, upper: int, lower: int, profile: RoomProfile, rate: Fraction,
) -> DecayFit:
    bounds = (upper, lower)
    if trace.energy == 0:
        return DecayFit(metric, bounds, "zero_energy")
    if upper not in trace.first_at_or_below or lower not in trace.first_at_or_below:
        return DecayFit(metric, bounds, "range_unavailable")
    start, bracket_start = trace.first_at_or_below[upper]
    end = trace.last_at_or_above[lower] + 1
    if end <= start:
        return DecayFit(metric, bounds, "insufficient_fit_points")
    interval = profile.arrival_sample + start, profile.arrival_sample + end
    values = trace.levels[start:end]
    count = len(values)
    endpoint_levels = values[0], values[-1]
    if count < 3:
        return DecayFit(metric, bounds, "insufficient_fit_points", interval, count, endpoint_levels)

    center = (count - 1) / 2
    mean = fsum(values) / count
    sample_variance_sum = count * (count**2 - 1) / 12
    slope = fsum((index - center) * (value - mean) for index, value in enumerate(values)) / sample_variance_sum
    residual = sqrt(fsum((value - mean - slope * (index - center))**2
                         for index, value in enumerate(values)) / count)
    slope_per_second = Fraction(slope) * rate
    if slope >= 0:
        return DecayFit(metric, bounds, "nondecaying", interval, count, endpoint_levels,
                        slope_per_second, residual)
    bracket_end = max(end - 1, trace.first_at_or_below[lower][0])
    status = _fit_status(trace, profile, bracket_start, bracket_end)
    return DecayFit(metric, bounds, status, interval, count, endpoint_levels,
                    slope_per_second, residual, -60 / slope_per_second)


def _split(trace: _DecayTrace, cutoff: Fraction, offset: int, profile: RoomProfile) -> EnergySplit:
    start_late = profile.arrival_sample + offset
    if start_late >= profile.integration_end_exclusive:
        return EnergySplit(cutoff, start_late, "insufficient_late_support",
                           Fraction(trace.energy, trace.denominator), None)
    late = trace.tail_at_split[offset]
    early = trace.energy - late
    early_energy = Fraction(early, trace.denominator)
    late_energy = Fraction(late, trace.denominator)
    if trace.energy == 0:
        return EnergySplit(cutoff, start_late, "zero_total_energy", early_energy, late_energy)
    if not profile.tail_qualified:
        return EnergySplit(cutoff, start_late, "unqualified_tail", early_energy, late_energy)
    if trace.scaled_noise_floor and (
        not _passes_noise(early, offset, trace.scaled_noise_floor)
        or not _passes_noise(late, profile.integration_end_exclusive - start_late, trace.scaled_noise_floor)
    ):
        return EnergySplit(cutoff, start_late, "noise_limited", early_energy, late_energy)
    if early == 0:
        return EnergySplit(cutoff, start_late, "zero_early_energy", early_energy, late_energy,
                           early_fraction=Fraction(0))
    if late == 0:
        return EnergySplit(cutoff, start_late, "zero_late_energy", early_energy, late_energy,
                           early_fraction=Fraction(1))
    return EnergySplit(cutoff, start_late, "qualified", early_energy, late_energy,
                       _level_db(early, late), Fraction(early, trace.energy))


def analyze_room_acoustics(
    windows: tuple[CaptureWindow, ...] | list[CaptureWindow], *,
    channel: str, path: RoomPath, profile: RoomProfile,
) -> RoomAcoustics:
    """Measure one declared position pair and band from complete observed data."""
    if type(path) is not RoomPath or type(profile) is not RoomProfile:
        raise ValueError("a RoomPath and RoomProfile are required")
    epoch, observed_interval, samples = _read_response(windows, channel, profile)
    if path.band_hz[1] > epoch.rate_hz / 2:
        raise ValueError("the declared band must fit the capture Nyquist frequency")
    first_fifty, first_eighty = (ceil(epoch.rate_hz * cutoff) for cutoff in CUTOFFS)
    trace = _decay_trace(samples, (first_fifty, first_eighty), profile.noise)
    edt, t20, t30 = (_fit(trace, name, high, low, profile, epoch.rate_hz) for name, high, low in DECAY_RANGES)
    return RoomAcoustics(
        path, epoch, channel, observed_interval, profile, Fraction(trace.energy, trace.denominator),
        tuple(trace.levels), edt, t20, t30,
        _split(trace, CUTOFFS[0], first_fifty, profile),
        _split(trace, CUTOFFS[1], first_eighty, profile),
    )
