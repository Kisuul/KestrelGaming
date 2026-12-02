"""Bounded offline impulse response from paired sample-clocked captures."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import isfinite, lcm
from typing import Literal, Union

from reference_oscilloscope import CaptureWindow, MAX_HISTORY_FRAMES, MAX_SAMPLE_INDEX, _check_integer
from reference_phase_coherence import ExactComplex, _dft_bin, _negative_root


MAX_TRANSFORM_LENGTH = 256
Scalar = Union[int, float, Fraction]
BinStatus = Literal["qualified", "unexcited", "below_floor", "unresolved"]
ZERO_COMPLEX = (Fraction(0), Fraction(0))


def _nonnegative(value: Scalar, label: str) -> Fraction:
    if (type(value) not in (int, float, Fraction)
            or (type(value) is float and not isfinite(value))
            or value < 0):
        raise ValueError(f"{label} must be a finite nonnegative number")
    return Fraction(value)


@dataclass(frozen=True)
class TimingCorrection:
    """The independently measured acquisition offset to subtract from delays."""

    offset_samples: int
    evidence: str

    def __post_init__(self) -> None:
        _check_integer(self.offset_samples, "timing offset", -MAX_SAMPLE_INDEX, MAX_SAMPLE_INDEX)
        if type(self.evidence) is not str or not self.evidence.strip():
            raise ValueError("the timing correction needs acquisition evidence")


@dataclass(frozen=True)
class ImpulseProfile:
    response_frames: int
    arrival_threshold: Scalar
    transform_length: int | None = None
    excitation_power_floor: Scalar = 0
    regularization: Scalar = 0
    arrival_interval: tuple[int, int] | None = None
    pre_guard_frames: int = 0
    post_guard_frames: int = 0
    correction: TimingCorrection | None = None

    def __post_init__(self) -> None:
        _check_integer(self.response_frames, "response frames", 1, MAX_HISTORY_FRAMES)
        _check_integer(self.pre_guard_frames, "pre-guard frames", 0, MAX_HISTORY_FRAMES)
        _check_integer(self.post_guard_frames, "post-guard frames", 0, MAX_HISTORY_FRAMES)
        threshold = _nonnegative(self.arrival_threshold, "arrival threshold")
        if threshold == 0:
            raise ValueError("the arrival threshold must be positive")
        floor = _nonnegative(self.excitation_power_floor, "excitation power floor")
        regularization = _nonnegative(self.regularization, "regularization")
        if self.transform_length is not None:
            _check_integer(self.transform_length, "transform length", 1, MAX_TRANSFORM_LENGTH)
        elif floor or regularization:
            raise ValueError("the power floor and regularization require a transform")
        interval = self.arrival_interval
        if interval is not None and (
            type(interval) is not tuple or len(interval) != 2
            or any(type(edge) is not int for edge in interval)
            or not 0 <= interval[0] < interval[1] <= self.response_frames
        ):
            raise ValueError("the arrival interval must be inside the response support")
        if self.correction is not None and type(self.correction) is not TimingCorrection:
            raise ValueError("the timing correction must be a TimingCorrection")
        object.__setattr__(self, "arrival_threshold", threshold)
        object.__setattr__(self, "excitation_power_floor", floor)
        object.__setattr__(self, "regularization", regularization)


@dataclass(frozen=True)
class ResponseBin:
    frequency_hz: Fraction
    excitation_power: Fraction
    transfer: ExactComplex | None
    status: BinStatus


@dataclass(frozen=True)
class Arrival:
    observed_sample: int
    observed_delay_samples: int
    corrected_delay_samples: int
    corrected_delay_seconds: Fraction
    signed_amplitude: Fraction


@dataclass(frozen=True)
class ImpulseResponse:
    excitation: CaptureWindow
    capture: CaptureWindow
    excitation_channel: str
    response_channel: str
    profile: ImpulseProfile
    analyzed_response_interval: tuple[int, int]
    bins: tuple[ResponseBin, ...]
    inverse_grid: tuple[Fraction, ...] | None
    taps: tuple[Fraction, ...] | None
    residual: tuple[Fraction, ...] | None
    first_arrival: Arrival | None
    strongest_peak: Arrival | None

    @property
    def valid_bin_mask(self) -> tuple[bool, ...]:
        return tuple(point.status == "qualified" for point in self.bins)


def _select_plane(capture: CaptureWindow, channel: str) -> tuple[Fraction, ...]:
    if type(channel) is not str or channel not in capture.epoch.channel_ids:
        raise ValueError("each channel must name a plane in its capture")
    plane = capture.planes[capture.epoch.channel_ids.index(channel)]
    return tuple(Fraction(value) for value in plane)


def _spectral_bin(
    reference: ExactComplex, measured: ExactComplex, frequency: Fraction,
    profile: ImpulseProfile, numerical_floor: Fraction,
) -> ResponseBin:
    xr, xi = reference
    yr, yi = measured
    power = xr * xr + xi * xi
    if power == 0:
        return ResponseBin(frequency, power, None, "unexcited")
    if power < profile.excitation_power_floor:
        return ResponseBin(frequency, power, None, "below_floor")
    if power <= numerical_floor:
        return ResponseBin(frequency, power, None, "unresolved")
    denominator = power + profile.regularization
    value = ((xr * yr + xi * yi) / denominator, (xr * yi - xi * yr) / denominator)
    return ResponseBin(frequency, power, value, "qualified")


def _integer_scale(values: tuple[Fraction, ...]) -> tuple[tuple[int, ...], int]:
    """Lift rational values to a shared denominator before a sum of products."""
    denominator = lcm(*(value.denominator for value in values))
    return tuple(value.numerator * (denominator // value.denominator)
                 for value in values), denominator


def _integer_pairs(pairs: tuple[ExactComplex, ...]) -> tuple[tuple[tuple[int, int], ...], int]:
    values, denominator = _integer_scale(tuple(part for pair in pairs for part in pair))
    return tuple(zip(values[::2], values[1::2])), denominator


def _inverse_grid(bins: tuple[ResponseBin, ...], roots: tuple[ExactComplex, ...]) -> tuple[Fraction, ...]:
    size = len(roots)
    coefficients = []
    for index, point in enumerate(bins):
        real, imag = point.transfer if point.transfer is not None else ZERO_COMPLEX
        # DC and even Nyquist have no negative-frequency partner.
        weight = 1 if 2 * index % size == 0 else 2
        coefficients.append((weight * real, weight * imag))
    spectrum, spectrum_scale = _integer_pairs(tuple(coefficients))
    basis, basis_scale = _integer_pairs(roots)
    denominator = size * spectrum_scale * basis_scale
    grid = []
    for index in range(size):
        total = 0
        for k, (real, imag) in enumerate(spectrum):
            cosine, negative_sine = basis[k * index % size]
            total += real * cosine + imag * negative_sine
        grid.append(Fraction(total, denominator))
    return tuple(grid)


def _deconvolve(
    source: tuple[Fraction, ...], observed: tuple[Fraction, ...],
    rate: Fraction, size: int, profile: ImpulseProfile,
) -> tuple[tuple[ResponseBin, ...], tuple[Fraction, ...] | None]:
    roots = tuple(_negative_root(index, size) for index in range(size))
    # Use a scale-relative guard for cancellation at represented trigonometric roots.
    numerical_floor = (sum(map(abs, source)) / 2**48)**2
    points = []
    for index in range(size // 2 + 1):
        weights = tuple(roots[index * n % size] for n in range(len(observed)))
        resolved_axes = 4 * index % size == 0
        points.append(_spectral_bin(
            _dft_bin(source, weights), _dft_bin(observed, weights),
            index * rate / size, profile, Fraction(0) if resolved_axes else numerical_floor,
        ))
    bins = tuple(points)
    if all(point.transfer is None for point in bins):
        return bins, None
    return bins, _inverse_grid(bins, roots)


def _linear_residual(
    source: tuple[Fraction, ...], taps: tuple[Fraction, ...], observed: tuple[Fraction, ...],
) -> tuple[Fraction, ...]:
    excitation, input_scale = _integer_scale(source)
    response, response_scale = _integer_scale(taps)
    prediction = [0] * len(observed)
    for index, sample in enumerate(excitation):
        for delay, tap in enumerate(response):
            prediction[index + delay] += sample * tap
    denominator = input_scale * response_scale
    return tuple(value - Fraction(model, denominator) for value, model in zip(observed, prediction))


def _arrival(
    delay: int, amplitude: Fraction, excitation: CaptureWindow, profile: ImpulseProfile,
) -> Arrival:
    correction = 0 if profile.correction is None else profile.correction.offset_samples
    corrected = delay - correction
    return Arrival(
        excitation.start_sample + delay, delay, corrected,
        corrected / excitation.epoch.rate_hz, amplitude,
    )


def measure_impulse_response(
    excitation: CaptureWindow, capture: CaptureWindow, *,
    excitation_channel: str, response_channel: str, profile: ImpulseProfile,
) -> ImpulseResponse:
    """Use one common-clock pair and a complete declared linear recording."""
    if type(excitation) is not CaptureWindow or type(capture) is not CaptureWindow:
        raise ValueError("the excitation and response must be complete capture windows")
    if type(profile) is not ImpulseProfile:
        raise ValueError("an ImpulseProfile is required")

    reference_epoch, response_epoch = excitation.epoch, capture.epoch
    if (reference_epoch.clock_domain != response_epoch.clock_domain
            or reference_epoch.epoch_id != response_epoch.epoch_id
            or reference_epoch.origin_sample != response_epoch.origin_sample
            or reference_epoch.rate_hz != response_epoch.rate_hz):
        raise ValueError("both captures must use the same sample clock, epoch, origin, and rate")

    start = excitation.start_sample
    stop = start + excitation.frame_count + profile.response_frames - 1
    if (capture.start_sample > start - profile.pre_guard_frames
            or capture.end_sample_exclusive < stop + profile.post_guard_frames):
        raise ValueError("the response capture must cover the complete linear interval and requested guards")

    size = profile.transform_length
    if size is None and excitation.frame_count != 1:
        raise ValueError("direct extraction requires a single-sample excitation")
    if size is not None and size < stop - start:
        raise ValueError("the transform is shorter than the complete linear interval")
    source = _select_plane(excitation, excitation_channel)
    samples = _select_plane(capture, response_channel)
    observed = samples[start - capture.start_sample:stop - capture.start_sample]

    bins = ()
    grid = taps = None
    if size is None:
        if source[0] != 0:
            taps = tuple(value / source[0] for value in observed)
    else:
        bins, grid = _deconvolve(source, observed, reference_epoch.rate_hz, size, profile)
        if grid is not None:
            taps = grid[:profile.response_frames]

    residual = first = strongest = None
    if taps is not None:
        residual = _linear_residual(source, taps, observed)
        interval = profile.arrival_interval or (0, profile.response_frames)
        candidates = range(*interval)
        first_index = next((i for i in candidates if abs(taps[i]) >= profile.arrival_threshold), None)
        if first_index is not None:
            first = _arrival(first_index, taps[first_index], excitation, profile)
        peak_index = max(candidates, key=lambda index: abs(taps[index]))
        if taps[peak_index] != 0:
            strongest = _arrival(peak_index, taps[peak_index], excitation, profile)

    return ImpulseResponse(
        excitation, capture, excitation_channel, response_channel, profile, (start, stop),
        bins, grid, taps, residual, first, strongest,
    )
