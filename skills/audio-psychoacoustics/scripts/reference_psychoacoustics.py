"""Bounded offline bandwidth and power checks for a declared piecewise model."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Iterator

from reference_noise_snr_sinad import _decibels
from reference_oscilloscope import _is_label
from reference_pitch_tracking import Scalar, _scalar


MAX_BANDS = 1024
HzInterval = tuple[Fraction, Fraction]


def erb_bandwidth_hz(center_hz: Scalar) -> Fraction:
    """Evaluate the LTFAT nominal auditory bandwidth approximation."""
    center = _scalar(center_hz, "center frequency")
    if center < 0:
        raise ValueError("center frequency must be nonnegative")
    return Fraction("24.7") + center / Fraction("9.265")


def _interval(lower: Scalar, upper: Scalar) -> HzInterval:
    low = _scalar(lower, "lower frequency")
    high = _scalar(upper, "upper frequency")
    if not 0 <= low < high:
        raise ValueError("frequency intervals must have nonnegative, increasing edges")
    return low, high


@dataclass(frozen=True)
class ConstantBand:
    """One half-open interval with a constant nonnegative density or power gain."""

    lower_hz: Scalar
    upper_hz: Scalar
    value: Scalar

    def __post_init__(self) -> None:
        low, high = _interval(self.lower_hz, self.upper_hz)
        value = _scalar(self.value, "band value")
        if value < 0:
            raise ValueError("band density or gain must be nonnegative")
        object.__setattr__(self, "lower_hz", low)
        object.__setattr__(self, "upper_hz", high)
        object.__setattr__(self, "value", value)

    @property
    def width_hz(self) -> Fraction:
        return self.upper_hz - self.lower_hz


def _bands(values: tuple[ConstantBand, ...]) -> tuple[ConstantBand, ...]:
    if (type(values) not in (tuple, list) or len(values) > MAX_BANDS
            or any(type(value) is not ConstantBand for value in values)):
        raise ValueError(f"supply at most {MAX_BANDS} bands")
    bands = tuple(values)
    if any(left.upper_hz > right.lower_hz for left, right in zip(bands, bands[1:])):
        raise ValueError("bands must be ordered without overlap")
    return bands


@dataclass(frozen=True)
class NoiseSpectrum:
    source_id: str
    sample_rate_hz: Scalar
    power_unit: str
    density_bands: tuple[ConstantBand, ...]

    def __post_init__(self) -> None:
        if not all(map(_is_label, (self.source_id, self.power_unit))):
            raise ValueError("identify the noise spectrum and its power unit")
        rate = _scalar(self.sample_rate_hz, "sample rate")
        if rate <= 0:
            raise ValueError("sample rate must be positive")
        bands = _bands(self.density_bands)
        if bands and bands[-1].upper_hz > rate / 2:
            raise ValueError("one-sided noise density must stay within Nyquist")
        object.__setattr__(self, "sample_rate_hz", rate)
        object.__setattr__(self, "density_bands", bands)

    @property
    def nyquist_hz(self) -> Fraction:
        return self.sample_rate_hz / 2


@dataclass(frozen=True)
class PowerGainProfile:
    model_id: str
    peak_power_gain: Scalar
    gain_bands: tuple[ConstantBand, ...]

    def __post_init__(self) -> None:
        if not _is_label(self.model_id):
            raise ValueError("identify the filter model")
        peak = _scalar(self.peak_power_gain, "peak power gain")
        bands = _bands(self.gain_bands)
        if peak <= 0 or any(band.value > peak for band in bands):
            raise ValueError("declare a positive peak that bounds the modeled power gains")
        object.__setattr__(self, "peak_power_gain", peak)
        object.__setattr__(self, "gain_bands", bands)

    @property
    def declared_gain_area_hz(self) -> Fraction:
        return sum((band.width_hz * band.value for band in self.gain_bands), Fraction(0))


@dataclass(frozen=True)
class TonalTarget:
    target_id: str
    frequency_hz: Scalar
    power: Scalar
    power_unit: str

    def __post_init__(self) -> None:
        if not all(map(_is_label, (self.target_id, self.power_unit))):
            raise ValueError("identify the target and its power unit")
        frequency = _scalar(self.frequency_hz, "target frequency")
        power = _scalar(self.power, "target power")
        if frequency < 0 or power < 0:
            raise ValueError("target frequency and power must be nonnegative")
        object.__setattr__(self, "frequency_hz", frequency)
        object.__setattr__(self, "power", power)


@dataclass(frozen=True)
class FrequencySlice:
    interval_hz: HzInterval
    noise_density: Fraction | None
    power_gain: Fraction | None

    @property
    def width_hz(self) -> Fraction:
        return self.interval_hz[1] - self.interval_hz[0]

    @property
    def broadband_noise_power(self) -> Fraction | None:
        return self.noise_density * self.width_hz if self.noise_density is not None else None

    @property
    def filtered_noise_power(self) -> Fraction | None:
        if self.power_gain == 0 or self.noise_density == 0:
            return Fraction(0)
        if self.power_gain is None or self.noise_density is None:
            return None
        return self.power_gain * self.noise_density * self.width_hz


@dataclass(frozen=True)
class NoisePower:
    power: Fraction | None
    missing_intervals_hz: tuple[HzInterval, ...]

    @property
    def missing_width_hz(self) -> Fraction:
        return sum((high - low for low, high in self.missing_intervals_hz), Fraction(0))


@dataclass(frozen=True)
class AuditoryBandAnalysis:
    spectrum: NoiseSpectrum
    profile: PowerGainProfile
    requested_hz: HzInterval
    slices: tuple[FrequencySlice, ...]
    broadband_noise: NoisePower
    filtered_noise: NoisePower
    target: TonalTarget | None
    target_gain: Fraction | None

    @property
    def missing_gain_intervals_hz(self) -> tuple[HzInterval, ...]:
        return tuple(part.interval_hz for part in self.slices if part.power_gain is None)

    @property
    def represented_gain_area_hz(self) -> Fraction:
        return sum((part.width_hz * part.power_gain for part in self.slices
                    if part.power_gain is not None), Fraction(0))

    @property
    def represented_erb_hz(self) -> Fraction:
        return self.represented_gain_area_hz / self.profile.peak_power_gain

    @property
    def gain_area_above_nyquist_hz(self) -> Fraction:
        nyquist = self.spectrum.nyquist_hz
        return sum((band.value * (band.upper_hz - max(nyquist, band.lower_hz))
                    for band in self.profile.gain_bands if band.upper_hz > nyquist), Fraction(0))

    @property
    def filtered_target_power(self) -> Fraction | None:
        if self.target is None or self.target_gain is None:
            return None
        return self.target.power * self.target_gain

    @property
    def broadband_snr_db(self) -> float | None:
        power = self.target.power if self.target is not None else None
        return _snr(power, self.broadband_noise.power)

    @property
    def filtered_snr_db(self) -> float | None:
        return _snr(self.filtered_target_power, self.filtered_noise.power)


def _snr(target_power: Fraction | None, noise_power: Fraction | None) -> float | None:
    if target_power is None or noise_power is None or (target_power == 0 and noise_power == 0):
        return None
    return _decibels(target_power, noise_power)


def _values_at(
    bands: tuple[ConstantBand, ...], frequencies: tuple[Fraction, ...],
) -> Iterator[Fraction | None]:
    source = iter(bands)
    band = next(source, None)
    for frequency in frequencies:
        while band is not None and band.upper_hz <= frequency:
            band = next(source, None)
        yield band.value if band is not None and band.lower_hz <= frequency else None


def _partition(
    spectrum: NoiseSpectrum, profile: PowerGainProfile, interval: HzInterval,
) -> tuple[FrequencySlice, ...]:
    low, high = interval
    edges = {low, high}
    for band in (*spectrum.density_bands, *profile.gain_bands):
        edges.update(edge for edge in (band.lower_hz, band.upper_hz) if low < edge < high)
    ordered = sorted(edges)
    starts = tuple(ordered[:-1])
    densities = _values_at(spectrum.density_bands, starts)
    gains = _values_at(profile.gain_bands, starts)
    return tuple(FrequencySlice((start, end), density, gain) for start, end, density, gain
                 in zip(starts, ordered[1:], densities, gains, strict=True))


def _integrate(slices: tuple[FrequencySlice, ...], *, filtered: bool) -> NoisePower:
    total = Fraction(0)
    missing = []
    for part in slices:
        power = part.filtered_noise_power if filtered else part.broadband_noise_power
        if power is None:
            missing.append(part.interval_hz)
        else:
            total += power
    return NoisePower(None if missing else total, tuple(missing))


def analyze_band_noise(
    spectrum: NoiseSpectrum, profile: PowerGainProfile, *,
    band_hz: tuple[Scalar, Scalar] | None = None, target: TonalTarget | None = None,
) -> AuditoryBandAnalysis:
    """Integrate the one-sided density over the requested band at declared power gains."""
    if type(spectrum) is not NoiseSpectrum or type(profile) is not PowerGainProfile:
        raise ValueError("supply a noise spectrum and a power gain profile")
    if band_hz is None:
        band = (Fraction(0), spectrum.nyquist_hz)
    else:
        if type(band_hz) is not tuple or len(band_hz) != 2:
            raise ValueError("supply a pair of analysis band edges")
        band = _interval(*band_hz)
    if band[1] > spectrum.nyquist_hz:
        raise ValueError("the requested band must stay within Nyquist")
    if target is not None:
        if type(target) is not TonalTarget or target.power_unit != spectrum.power_unit:
            raise ValueError("the target and noise must use the same declared power unit")
        if not band[0] <= target.frequency_hz < band[1]:
            raise ValueError("the target must lie within the half-open requested band")

    slices = _partition(spectrum, profile, band)
    target_gain = None
    if target is not None:
        target_gain = next(part.power_gain for part in slices
                           if part.interval_hz[0] <= target.frequency_hz < part.interval_hz[1])
    return AuditoryBandAnalysis(
        spectrum, profile, band, slices, _integrate(slices, filtered=False),
        _integrate(slices, filtered=True), target, target_gain,
    )
