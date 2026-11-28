"""Calibrated-air-pressure Leq and Fast/Slow reference on exact sample support."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace
from fractions import Fraction
from math import expm1, hypot, isfinite, log10, pi
from typing import Iterable, Literal, Sequence

from reference_dropout_detection import FrameInterval
from reference_envelope_dynamics import MAX_SAMPLE_RATE, _follower_step
from reference_filter_design import Biquad, FilterStream, SOSDesign, frequency_response
from reference_levels import level_db
from reference_oscilloscope import MAX_BLOCK_FRAMES, MAX_SAMPLE_INDEX, PCMSample, ScopeEpoch, _check_integer, _freeze_planes
from reference_timebase import DiscontinuityError, SampleRate, SampleTimeline


AIR_REFERENCE_PA = Fraction(1, 50000)
FrequencyWeight = Literal["A", "C", "Z"]
_FAST_TAU = Fraction(1, 8)
_SLOW_TAU = Fraction(1)
_A_C_POLES_HZ = (20.598997, 107.65265, 737.86223, 12194.217)


def _pressure_level(power: Fraction) -> float:
    if power == 0:
        return float("-inf")
    relative = power / AIR_REFERENCE_PA**2
    return 10 * (log10(relative.numerator) - log10(relative.denominator))


def calibration_gain(calibrator_db_spl: float, observed_rms_units: float) -> float:
    """Return Pa per input unit for a declared calibrator level and observed RMS."""
    try:
        finite = all(
            type(value) in (int, float) and isfinite(value)
            for value in (calibrator_db_spl, observed_rms_units)
        )
    except OverflowError:
        finite = False
    if not finite or observed_rms_units <= 0:
        raise ValueError("calibrator level and positive observed RMS must be finite")
    exponent = log10(float(AIR_REFERENCE_PA)) + calibrator_db_spl / 20 - log10(observed_rms_units)
    try:
        gain = 10.0**exponent
    except OverflowError as exc:
        raise ValueError("calibration gain exceeds the numeric range") from exc
    if gain == 0 or not isfinite(gain):
        raise ValueError("calibration gain exceeds the numeric range")
    return gain


@dataclass(frozen=True)
class WeightingProfile:
    name: FrequencyWeight
    revision: str
    design: SOSDesign | None = None
    checked_band_hz: tuple[Fraction, Fraction] | None = None

    def __post_init__(self) -> None:
        if type(self.name) is not str or self.name not in ("A", "C", "Z"):
            raise ValueError("declare A, C, or Z weighting")
        if type(self.revision) is not str or not self.revision.strip():
            raise ValueError("declare a weighting revision")
        if self.name == "Z":
            if self.design is not None:
                raise ValueError("the Z reference uses identity weighting")
        elif type(self.design) is not SOSDesign:
            raise ValueError("A or C weighting requires a declared SOS design")
        if self.checked_band_hz is not None:
            band = self.checked_band_hz
            if type(band) is not tuple or len(band) != 2 or any(type(edge) is not Fraction for edge in band):
                raise ValueError("use two exact frequency limits for the checked band")
            low, high = band
            if not 0 <= low < high or (self.design is not None and high > self.design.sample_rate_hz / 2):
                raise ValueError("checked band must be ordered and within the design Nyquist limit")


Z_WEIGHTING = WeightingProfile("Z", "identity")


def analog_weighting_db(name: FrequencyWeight, frequency_hz: Fraction) -> float:
    """Analog target relative to the same response at 1 kHz."""
    if type(name) is not str or name not in ("A", "C", "Z"):
        raise ValueError("declare A, C, or Z weighting")
    if type(frequency_hz) is not Fraction or not 0 <= frequency_hz <= MAX_SAMPLE_RATE / 2:
        raise ValueError("frequency must be an exact nonnegative value within the reference range")
    if name == "Z":
        return 0.0
    if frequency_hz == 0:
        return float("-inf")
    frequency = float(frequency_hz)
    if frequency == 0:
        raise ValueError("frequency is below the numeric range")

    def log_magnitude(f: float) -> float:
        f1, f2, f3, f4 = _A_C_POLES_HZ
        log_f = log10(f)
        c = 2 * (log10(f4) + log_f - log10(hypot(f, f1)) - log10(hypot(f, f4)))
        if name == "C":
            return c
        return c + 2 * log_f - log10(hypot(f, f2)) - log10(hypot(f, f3))

    return 20 * (log_magnitude(frequency) - log_magnitude(1000.0))


def bilinear_weighting(name: Literal["A", "C"], sample_rate_hz: Fraction) -> WeightingProfile:
    """Experimental target approximation with normalization at 1 kHz."""
    if type(name) is not str or name not in ("A", "C"):
        raise ValueError("the bilinear example supports A and C")
    if type(sample_rate_hz) is not Fraction or not 2000 < sample_rate_hz <= 384000:
        raise ValueError("supply an exact design rate above 2 kHz and at most 384 kHz")
    fs = float(sample_rate_hz)
    f1, f2, f3, f4 = _A_C_POLES_HZ
    pairs = [(f1, f1, 1), (f4, f4, -1)]
    if name == "A":
        pairs.insert(1, (f2, f3, 1))
    sections = []
    for first, second, zero in pairs:
        a, b = ((fs - pi * f) / (fs + pi * f) for f in (first, second))
        sections.append(Biquad(1.0, -2.0 * zero, 1.0, -(a + b), a * b))
    design = SOSDesign(sample_rate_hz, tuple(sections), f"Experimental {name} weighting")
    at_1khz = abs(frequency_response(design, Fraction(1000)))
    if at_1khz == 0 or not isfinite(at_1khz):
        raise ValueError("cannot resolve a finite nonzero gain at 1 kHz")
    gain = 1 / at_1khz
    first = replace(sections[0], b0=gain, b1=sections[0].b1 * gain, b2=gain)
    normalized = replace(design, sections=(first, *sections[1:]))
    checked_band = (Fraction(20), Fraction(4000)) if sample_rate_hz == 48000 else None
    return WeightingProfile(name, "experimental bilinear normalized at 1 kHz", normalized, checked_band)


def _check_profile(epoch: ScopeEpoch, calibration_id: str, weighting: WeightingProfile) -> SampleRate:
    if type(epoch) is not ScopeEpoch or epoch.units != "Pa":
        raise ValueError("declare a calibrated pressure epoch in Pa")
    if type(calibration_id) is not str or not calibration_id.strip():
        raise ValueError("provide a calibration identifier")
    if type(weighting) is not WeightingProfile:
        raise ValueError("provide a WeightingProfile")
    rate = epoch.rate_hz
    if not 1 <= rate <= MAX_SAMPLE_RATE:
        raise ValueError("sample rate is outside the reference range")
    if weighting.design is not None and weighting.design.sample_rate_hz != rate:
        raise ValueError("weighting design rate must match the pressure epoch")
    if weighting.checked_band_hz is not None and weighting.checked_band_hz[1] > rate / 2:
        raise ValueError("checked band exceeds the pressure epoch Nyquist limit")
    return SampleRate(rate.numerator, rate.denominator)


@dataclass(frozen=True)
class TimeWeightedLevel:
    ready_sample_exclusive: int
    rms_pa: float

    @property
    def mean_square_pa2(self) -> Fraction:
        return Fraction(self.rms_pa)**2

    @property
    def level_db(self) -> float:
        return level_db(self.rms_pa, float(AIR_REFERENCE_PA))


@dataclass(frozen=True)
class PressurePeak:
    sample: int
    pressure_pa: PCMSample

    @property
    def sample_peak_db(self) -> float:
        return level_db(abs(self.pressure_pa), float(AIR_REFERENCE_PA))


@dataclass(frozen=True)
class PressureChannel:
    channel_id: str
    squared_pressure_sum: Fraction
    fast_end: TimeWeightedLevel
    slow_end: TimeWeightedLevel
    fast_max: TimeWeightedLevel
    slow_max: TimeWeightedLevel
    sample_peak: PressurePeak


@dataclass(frozen=True)
class SPLBlock:
    epoch: ScopeEpoch
    calibration_id: str
    weighting: WeightingProfile
    interval: FrameInterval
    channels: tuple[PressureChannel, ...]


class SPLStream:
    """Apply frequency weighting and preserve causal pressure histories."""

    def __init__(self, epoch: ScopeEpoch, *, calibration_id: str, weighting: WeightingProfile = Z_WEIGHTING):
        rate = _check_profile(epoch, calibration_id, weighting)
        self._clock = SampleTimeline(epoch.epoch_id, epoch.origin_sample, rate, len(epoch.channel_ids))
        self._start_epoch(epoch, calibration_id, weighting, self._new_filter(epoch, weighting))

    def _start_epoch(
        self, epoch: ScopeEpoch, calibration_id: str, weighting: WeightingProfile, filter_stream: FilterStream | None,
    ) -> None:
        self._epoch = epoch
        self._calibration_id = calibration_id
        self._weighting = weighting
        self._filter = filter_stream
        self._fast_beta = -expm1(-float(1 / (epoch.rate_hz * _FAST_TAU)))
        self._slow_beta = -expm1(-float(1 / (epoch.rate_hz * _SLOW_TAU)))
        self._fast = (0.0,) * len(epoch.channel_ids)
        self._slow = (0.0,) * len(epoch.channel_ids)

    @staticmethod
    def _new_filter(epoch: ScopeEpoch, weighting: WeightingProfile) -> FilterStream | None:
        if weighting.design is None:
            return None
        return FilterStream(weighting.design, epoch.epoch_id, epoch.origin_sample, len(epoch.channel_ids))

    @property
    def next_sample(self) -> int:
        return self._clock.next_sample

    def reset_epoch(
        self, epoch: ScopeEpoch, *, calibration_id: str | None = None, weighting: WeightingProfile | None = None,
    ) -> None:
        """Validate the new configuration and start fresh filter and detector histories."""
        calibration = self._calibration_id if calibration_id is None else calibration_id
        profile = self._weighting if weighting is None else weighting
        rate = _check_profile(epoch, calibration, profile)
        filter_stream = self._new_filter(epoch, profile)
        self._clock.reset_epoch(epoch.epoch_id, epoch.origin_sample, rate, len(epoch.channel_ids))
        self._start_epoch(epoch, calibration, profile, filter_stream)

    def _measure_channel(
        self, channel: str, samples: Sequence[PCMSample], span: FrameInterval, fast: float, slow: float,
    ) -> PressureChannel:
        fast_max = slow_max = None
        sum_squares = Fraction(0)
        peak_index, peak_value = max(enumerate(samples, span.start_sample), key=lambda entry: abs(entry[1]))
        for sample, pressure in enumerate(samples, span.start_sample):
            magnitude = abs(pressure)
            sum_squares += Fraction(pressure)**2
            fast, _ = _follower_step(fast, magnitude, self._fast_beta, self._fast_beta, "rms")
            slow, _ = _follower_step(slow, magnitude, self._slow_beta, self._slow_beta, "rms")
            if fast_max is None or fast > fast_max.rms_pa:
                fast_max = TimeWeightedLevel(sample + 1, fast)
            if slow_max is None or slow > slow_max.rms_pa:
                slow_max = TimeWeightedLevel(sample + 1, slow)
        return PressureChannel(
            channel, sum_squares,
            TimeWeightedLevel(span.end_sample_exclusive, fast), TimeWeightedLevel(span.end_sample_exclusive, slow),
            fast_max, slow_max, PressurePeak(peak_index, peak_value),
        )

    def ingest(
        self, *, epoch: ScopeEpoch, start_sample: int, pressure_planes: Sequence[Sequence[PCMSample]],
        overload: bool = False,
    ) -> SPLBlock:
        """Commit one valid contiguous block of calibrated pressure."""
        if type(epoch) is not ScopeEpoch or epoch != self._epoch:
            raise ValueError("block must use the current pressure epoch")
        if type(overload) is not bool or overload:
            raise ValueError("overloaded pressure is unavailable for measurement")
        frozen = _freeze_planes(pressure_planes, len(epoch.channel_ids), MAX_BLOCK_FRAMES)
        frames = len(frozen[0])
        _check_integer(start_sample, "block start", 0, MAX_SAMPLE_INDEX - frames)
        expected = self.next_sample
        if start_sample != expected:
            raise DiscontinuityError("gap" if start_sample > expected else "overlap", expected, start_sample)
        span = FrameInterval(start_sample, start_sample + frames)

        weighted = frozen
        trial_filter = None
        if self._filter is not None:
            # A filter result and its pressure metrics form one transaction.
            trial_filter = deepcopy(self._filter)
            weighted = trial_filter.push(start_sample, [list(plane) for plane in frozen])["planar_samples"]
        channels = tuple(
            self._measure_channel(label, plane, span, fast, slow)
            for label, plane, fast, slow in zip(epoch.channel_ids, weighted, self._fast, self._slow)
        )
        self._clock.ingest(start_sample, frames, len(channels))
        self._filter = trial_filter
        self._fast = tuple(result.fast_end.rms_pa for result in channels)
        self._slow = tuple(result.slow_end.rms_pa for result in channels)
        return SPLBlock(epoch, self._calibration_id, self._weighting, span, channels)


@dataclass(frozen=True)
class SPLSummary:
    epoch: ScopeEpoch
    calibration_id: str
    weighting: WeightingProfile
    channel_id: str
    requested: FrameInterval
    missing: tuple[FrameInterval, ...]
    observed_frames: int
    observed_exposure_pa2_seconds: Fraction
    fast_max: TimeWeightedLevel | None
    slow_max: TimeWeightedLevel | None
    observed_sample_peak: PressurePeak | None

    @property
    def requested_seconds(self) -> Fraction:
        return self.requested.frames / self.epoch.rate_hz

    @property
    def observed_seconds(self) -> Fraction:
        return self.observed_frames / self.epoch.rate_hz

    @property
    def observed_mean_square_pa2(self) -> Fraction | None:
        if not self.observed_frames:
            return None
        return self.observed_exposure_pa2_seconds / self.observed_seconds

    @property
    def observed_leq_db(self) -> float | None:
        power = self.observed_mean_square_pa2
        return _pressure_level(power) if power is not None else None

    @property
    def interval_leq_db(self) -> float | None:
        return self.observed_leq_db if not self.missing else None


def _measurement_clock(epoch: ScopeEpoch) -> tuple[str, str, Fraction, str, tuple[str, ...]]:
    return epoch.clock_domain, epoch.tap_id, epoch.rate_hz, epoch.units, epoch.channel_ids


def summarize_spl(
    blocks: Iterable[SPLBlock], *, epoch: ScopeEpoch, calibration_id: str, weighting: WeightingProfile,
    channel_id: str, requested: FrameInterval,
) -> SPLSummary:
    """Reduce whole measured blocks on one verified clock and report uncovered intervals."""
    _check_profile(epoch, calibration_id, weighting)
    if type(channel_id) is not str or channel_id not in epoch.channel_ids:
        raise ValueError("select a declared pressure channel")
    if type(requested) is not FrameInterval or requested.start_sample < epoch.origin_sample:
        raise ValueError("request a nonempty interval on the declared clock")

    channel_index = epoch.channel_ids.index(channel_id)
    cursor = requested.start_sample
    observed_frames = 0
    sum_squares = Fraction(0)
    gaps = []
    first_epoch = None
    one_epoch = True
    fast_max = slow_max = peak = None
    for block in blocks:
        if (
            type(block) is not SPLBlock or _measurement_clock(block.epoch) != _measurement_clock(epoch)
            or block.calibration_id != calibration_id or block.weighting != weighting
        ):
            raise ValueError("combine blocks on one calibrated tap, clock, layout, and weighting")
        span = block.interval
        if span.start_sample < cursor or span.end_sample_exclusive > requested.end_sample_exclusive:
            raise ValueError("use ordered, disjoint whole blocks inside the requested interval")
        if span.start_sample > cursor:
            gaps.append(FrameInterval(cursor, span.start_sample))
        cursor = span.end_sample_exclusive
        observed_frames += span.frames
        channel = block.channels[channel_index]
        sum_squares += channel.squared_pressure_sum
        if first_epoch is None:
            first_epoch = block.epoch
        one_epoch = one_epoch and block.epoch == first_epoch
        if fast_max is None or channel.fast_max.rms_pa > fast_max.rms_pa:
            fast_max = channel.fast_max
        if slow_max is None or channel.slow_max.rms_pa > slow_max.rms_pa:
            slow_max = channel.slow_max
        if peak is None or abs(channel.sample_peak.pressure_pa) > abs(peak.pressure_pa):
            peak = channel.sample_peak
    if cursor < requested.end_sample_exclusive:
        gaps.append(FrameInterval(cursor, requested.end_sample_exclusive))
    continuous = one_epoch and not gaps
    return SPLSummary(
        epoch, calibration_id, weighting, channel_id, requested, tuple(gaps), observed_frames,
        sum_squares / epoch.rate_hz, fast_max if continuous else None, slow_max if continuous else None, peak,
    )
