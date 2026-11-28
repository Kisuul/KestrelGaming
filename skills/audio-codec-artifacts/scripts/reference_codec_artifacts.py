"""Bounded PCM presentation alignment and codec artifact measurements."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import isfinite, log, log1p, log10
from typing import Sequence

from reference_dropout_detection import FrameInterval
from reference_oscilloscope import (
    MAX_HISTORY_FRAMES,
    MAX_SAMPLE_INDEX,
    CaptureWindow,
    PCMSample,
    Planes,
    ScopeEpoch,
    _check_integer,
    _freeze_planes,
)
from reference_phase_coherence import _dft_bin, _negative_root
from reference_psd import MAX_REFERENCE_NFFT


def _overlap(first: FrameInterval, second: FrameInterval) -> FrameInterval | None:
    start = max(first.start_sample, second.start_sample)
    end = min(first.end_sample_exclusive, second.end_sample_exclusive)
    return FrameInterval(start, end) if start < end else None


def _outside(whole: FrameInterval | None, part: FrameInterval | None) -> tuple[FrameInterval, ...]:
    if whole is None:
        return ()
    if part is None:
        return (whole,)
    parts = []
    if whole.start_sample < part.start_sample:
        parts.append(FrameInterval(whole.start_sample, part.start_sample))
    if part.end_sample_exclusive < whole.end_sample_exclusive:
        parts.append(FrameInterval(part.end_sample_exclusive, whole.end_sample_exclusive))
    return tuple(parts)


@dataclass(frozen=True)
class DecodeTiming:
    """Declared offsets within the full packet decode, before and after container trim."""

    full_decode_frames: int
    presentation_raw: FrameInterval
    returned_raw: FrameInterval
    presentation_start_sample: int

    def __post_init__(self) -> None:
        _check_integer(self.full_decode_frames, "full decode frames", 1, MAX_SAMPLE_INDEX)
        for interval in (self.presentation_raw, self.returned_raw):
            if type(interval) is not FrameInterval or interval.end_sample_exclusive > self.full_decode_frames:
                raise ValueError("raw ranges must lie within the full decode")
        _check_integer(
            self.presentation_start_sample, "presentation start", 0, MAX_SAMPLE_INDEX - self.presentation_raw.frames,
        )

    @property
    def missing_from_return_raw(self) -> tuple[FrameInterval, ...]:
        return _outside(self.presentation_raw, _overlap(self.presentation_raw, self.returned_raw))


@dataclass(frozen=True)
class DecodedWindow:
    """One supplied window at an offset within the decoder's returned PCM."""

    epoch: ScopeEpoch
    timing: DecodeTiming
    returned_offset: int
    planes: Planes

    def __post_init__(self) -> None:
        if type(self.epoch) is not ScopeEpoch or type(self.timing) is not DecodeTiming:
            raise ValueError("provide a ScopeEpoch and DecodeTiming for the decoded window")
        if self.timing.presentation_start_sample < self.epoch.origin_sample:
            raise ValueError("presentation start precedes its epoch")
        frozen = _freeze_planes(self.planes, len(self.epoch.channel_ids), MAX_HISTORY_FRAMES)
        _check_integer(
            self.returned_offset, "returned offset", 0, self.timing.returned_raw.frames - len(frozen[0]),
        )
        object.__setattr__(self, "planes", frozen)

    @property
    def raw_interval(self) -> FrameInterval:
        start = self.timing.returned_raw.start_sample + self.returned_offset
        return FrameInterval(start, start + len(self.planes[0]))


@dataclass(frozen=True)
class Alignment:
    reference_epoch: ScopeEpoch
    decoded_epoch: ScopeEpoch
    reference_channel: str
    decoded_channel: str
    delay_samples: int
    timing: DecodeTiming
    reference_window: FrameInterval
    decoded_raw_window: FrameInterval
    decoded_presented_window: FrameInterval | None
    reference_support: FrameInterval | None
    reference_samples: tuple[PCMSample, ...]
    decoded_samples: tuple[PCMSample, ...]

    @property
    def decoded_support(self) -> FrameInterval | None:
        if self.reference_support is None:
            return None
        return _shift(self.reference_support, self.delay_samples)

    @property
    def reference_unpaired(self) -> tuple[FrameInterval, ...]:
        return _outside(self.reference_window, self.reference_support)

    @property
    def decoded_unpaired(self) -> tuple[FrameInterval, ...]:
        return _outside(self.decoded_presented_window, self.decoded_support)

    @property
    def decoded_excluded_raw(self) -> tuple[FrameInterval, ...]:
        return _outside(self.decoded_raw_window, _overlap(self.decoded_raw_window, self.timing.presentation_raw))


def _clock(epoch: ScopeEpoch) -> tuple[str, str, int, Fraction]:
    return epoch.clock_domain, epoch.epoch_id, epoch.origin_sample, epoch.rate_hz


def _shift(interval: FrameInterval, frames: int) -> FrameInterval:
    return FrameInterval(interval.start_sample + frames, interval.end_sample_exclusive + frames)


def _plane(planes: Planes, epoch: ScopeEpoch, channel: str) -> tuple[PCMSample, ...]:
    if type(channel) is not str or channel not in epoch.channel_ids:
        raise ValueError("select a declared channel ID for each capture")
    return planes[epoch.channel_ids.index(channel)]


def align_codec_capture(
    reference: CaptureWindow, decoded: DecodedWindow, *,
    reference_channel: str, decoded_channel: str, delay_samples: int = 0,
) -> Alignment:
    """Pair only common samples after a declared presentation trim and signed delay."""
    if type(reference) is not CaptureWindow or type(decoded) is not DecodedWindow:
        raise ValueError("provide a reference CaptureWindow and a DecodedWindow")
    if _clock(reference.epoch) != _clock(decoded.epoch) or reference.epoch.units != decoded.epoch.units:
        raise ValueError("map both captures to the same clock, epoch, rate, and units before pairing")
    _check_integer(delay_samples, "declared delay", -MAX_SAMPLE_INDEX, MAX_SAMPLE_INDEX)
    x = _plane(reference.planes, reference.epoch, reference_channel)
    y = _plane(decoded.planes, decoded.epoch, decoded_channel)
    reference_window = FrameInterval(reference.start_sample, reference.end_sample_exclusive)
    raw_window = decoded.raw_interval
    timing = decoded.timing
    valid_raw = _overlap(raw_window, timing.presentation_raw)
    presented = support = None
    reference_samples = decoded_samples = ()
    if valid_raw is not None:
        presented = _shift(valid_raw, timing.presentation_start_sample - timing.presentation_raw.start_sample)
        start = max(reference_window.start_sample, presented.start_sample - delay_samples)
        stop = min(reference_window.end_sample_exclusive, presented.end_sample_exclusive - delay_samples)
        if start < stop:
            support = FrameInterval(start, stop)
            x_offset = start - reference_window.start_sample
            trim_offset = valid_raw.start_sample - raw_window.start_sample
            y_offset = trim_offset + (start + delay_samples - presented.start_sample)
            reference_samples = x[x_offset:x_offset + support.frames]
            decoded_samples = y[y_offset:y_offset + support.frames]

    return Alignment(
        reference.epoch, decoded.epoch, reference_channel, decoded_channel, delay_samples, timing,
        reference_window, raw_window, presented, support, reference_samples, decoded_samples,
    )


def _paired_window(
    pair: Alignment, interval: FrameInterval | None,
) -> tuple[FrameInterval, tuple[PCMSample, ...], tuple[PCMSample, ...]] | None:
    if type(pair) is not Alignment or (interval is not None and type(interval) is not FrameInterval):
        raise ValueError("provide an Alignment and an optional comparison interval")
    observed = pair.reference_support
    requested = observed if interval is None else interval
    if observed is None or requested is None or _overlap(observed, requested) != requested:
        return None
    start = requested.start_sample - observed.start_sample
    end = start + requested.frames
    return requested, pair.reference_samples[start:end], pair.decoded_samples[start:end]


def _finite_rational(value: int | float | Fraction, name: str) -> Fraction:
    if type(value) not in (int, float, Fraction) or (type(value) is float and not isfinite(value)):
        raise ValueError(f"{name} must be a finite real value")
    return Fraction(value)


def _power_db(ratio: Fraction) -> float:
    if ratio == 0:
        return float("-inf")
    if Fraction(1, 2) <= ratio <= 2:
        return 10 * log1p(float(ratio - 1)) / log(10)
    return 10 * (log10(ratio.numerator) - log10(ratio.denominator))


@dataclass(frozen=True)
class Peak:
    sample: int | None
    value: PCMSample


def _peak(samples: tuple[PCMSample, ...], start: int) -> Peak:
    offset, value = max(enumerate(samples), key=lambda entry: abs(entry[1]))
    return Peak(start + offset, value) if value else Peak(None, 0)


def _mean_square(samples: tuple[Fraction, ...]) -> Fraction:
    return sum((value * value for value in samples), Fraction(0)) / len(samples)


@dataclass(frozen=True)
class ResidualMeasurement:
    reference_interval: FrameInterval
    decoded_interval: FrameInterval
    reference_peak: Peak
    decoded_peak: Peak
    residual: tuple[Fraction, ...]
    reference_mean_square: Fraction
    decoded_mean_square: Fraction
    residual_mean_square: Fraction
    full_scale_amplitude: Fraction | None

    @property
    def residual_to_reference_power(self) -> Fraction | None:
        if self.reference_mean_square == 0:
            return None
        return self.residual_mean_square / self.reference_mean_square

    @property
    def residual_dbfs(self) -> float | None:
        if self.full_scale_amplitude is None:
            return None
        return _power_db(self.residual_mean_square / self.full_scale_amplitude**2)


def measure_residual(
    pair: Alignment, *, interval: FrameInterval | None = None,
    full_scale_amplitude: int | float | Fraction | None = None,
) -> ResidualMeasurement | None:
    """Return signed differences and exact powers over complete paired support."""
    scale = None
    if full_scale_amplitude is not None:
        scale = _finite_rational(full_scale_amplitude, "full-scale amplitude")
        if scale <= 0:
            raise ValueError("full-scale amplitude must be positive")
    window = _paired_window(pair, interval)
    if window is None:
        return None
    support, reference_samples, decoded_samples = window
    decoded_support = _shift(support, pair.delay_samples)
    reference = tuple(map(Fraction, reference_samples))
    decoded = tuple(map(Fraction, decoded_samples))
    residual = tuple(y - x for x, y in zip(reference, decoded))
    return ResidualMeasurement(
        support, decoded_support, _peak(reference_samples, support.start_sample),
        _peak(decoded_samples, decoded_support.start_sample), residual,
        _mean_square(reference), _mean_square(decoded), _mean_square(residual), scale,
    )


@dataclass(frozen=True)
class BandMeasurement:
    reference_interval: FrameInterval
    decoded_interval: FrameInterval
    band_hz: tuple[Fraction, Fraction]
    fft_size: int
    bin_indices: tuple[int, ...]
    reference_power: Fraction | None
    decoded_power: Fraction | None

    @property
    def change_db(self) -> float | None:
        if not self.reference_power or self.decoded_power is None:
            return None
        return _power_db(self.decoded_power / self.reference_power)


def _band_power(
    samples: tuple[PCMSample, ...], weights: tuple[Fraction, ...], window_energy: Fraction,
    fft_size: int, bins: tuple[int, ...],
) -> Fraction:
    # Keep products and power in range even when PCM and window scales differ.
    weighted = tuple(Fraction(sample) * weight for sample, weight in zip(samples, weights))
    if len(bins) == fft_size // 2 + 1:
        return sum(value**2 for value in weighted) / window_energy
    if not any(weighted):
        return Fraction(0)

    roots = tuple(_negative_root(turn, fft_size) for turn in range(fft_size))
    spectrum_power = Fraction(0)
    for index in bins:
        bin_roots = tuple(roots[(index * frame) % fft_size] for frame in range(len(weighted)))
        real, imaginary = _dft_bin(weighted, bin_roots)
        multiplier = 1 if index == 0 or 2 * index == fft_size else 2
        spectrum_power += multiplier * (real**2 + imaginary**2)
    # Sample rate cancels between density normalization and bin width.
    return spectrum_power / (fft_size * window_energy)


def measure_band_power(
    pair: Alignment, *, band_hz: tuple[int | float | Fraction, int | float | Fraction],
    window: Sequence[PCMSample], interval: FrameInterval | None = None, nfft: int | None = None,
) -> BandMeasurement | None:
    """Integrate identically windowed one-sided spectra over exact bin-center membership."""
    paired = _paired_window(pair, interval)
    if paired is None:
        return None
    support, reference, decoded = paired
    if type(band_hz) is not tuple or len(band_hz) != 2:
        raise ValueError("provide lower and upper band edges in Hz")
    low = _finite_rational(band_hz[0], "lower band edge")
    high = _finite_rational(band_hz[1], "upper band edge")
    rate = pair.reference_epoch.rate_hz
    nyquist = rate / 2
    if not 0 <= low < high <= nyquist:
        raise ValueError("band edges must be ordered from DC through Nyquist")
    size = support.frames
    if size < 2:
        raise ValueError("band measurement requires at least two paired frames")
    (window_values,) = _freeze_planes((window,), 1, MAX_HISTORY_FRAMES)
    if len(window_values) != size:
        raise ValueError("the same window must cover the full paired interval")
    weights = tuple(map(Fraction, window_values))
    window_energy = sum(weight**2 for weight in weights)
    if not window_energy:
        raise ValueError("window weights must have nonzero energy")
    fft_size = size if nfft is None else nfft
    _check_integer(fft_size, "FFT size", size, MAX_REFERENCE_NFFT)
    spacing = rate / fft_size
    bins = tuple(
        index for index in range(fft_size // 2 + 1)
        if low <= index * spacing < high or index * spacing == high == nyquist
    )
    return BandMeasurement(
        support, _shift(support, pair.delay_samples), (low, high), fft_size, bins,
        _band_power(reference, weights, window_energy, fft_size, bins) if bins else None,
        _band_power(decoded, weights, window_energy, fft_size, bins) if bins else None,
    )
