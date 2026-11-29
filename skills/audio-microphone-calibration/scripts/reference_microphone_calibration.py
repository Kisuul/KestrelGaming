"""Offline microphone calibration and qualified pressure conversion."""

from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass, field, replace
from fractions import Fraction
from math import hypot, isfinite, log, log1p, log10
from typing import Literal, Union

from reference_dropout_detection import FrameInterval
from reference_envelope_dynamics import MAX_SAMPLE_RATE
from reference_oscilloscope import CaptureWindow, ScopeEpoch, _check_integer, _is_label
from reference_spl_metering import calibration_gain


Number = Union[int, float, Fraction]
FrequencyBand = tuple[Fraction, Fraction]
_LN_10 = log(10)
_LOG10_2 = log10(2)
_LOG1P_LINEAR_LIMIT = Fraction(1, 2**53)


def _finite(value: Number, name: str) -> float:
    if type(value) not in (int, float, Fraction):
        raise ValueError(f"{name} must be a finite real number")
    try:
        numeric = float(value)
    except OverflowError as exc:
        raise ValueError(f"{name} exceeds the binary64 range") from exc
    if not isfinite(numeric) or (numeric == 0.0 and value != 0):
        raise ValueError(f"{name} exceeds the binary64 range")
    return numeric


def _check_ids(ids: tuple[str, ...]) -> None:
    if type(ids) is not tuple or any(not _is_label(value) for value in ids) or len(set(ids)) != len(ids):
        raise ValueError("correction identifiers must be distinct nonempty labels")


def _check_band(band: FrequencyBand, rate: Fraction) -> None:
    if type(band) is not tuple or len(band) != 2 or any(type(edge) is not Fraction for edge in band):
        raise ValueError("use two exact frequency bounds")
    if not 0 <= band[0] <= band[1] <= rate / 2:
        raise ValueError("frequency bounds must be ordered from zero through Nyquist")


@dataclass(frozen=True)
class SoundField:
    kind: Literal["pressure", "free_field", "diffuse_field"]
    incidence_deg: Fraction | None = None

    def __post_init__(self) -> None:
        if self.kind not in ("pressure", "free_field", "diffuse_field"):
            raise ValueError("declare the acoustic field")
        if self.kind == "free_field":
            if type(self.incidence_deg) is not Fraction or not 0 <= self.incidence_deg <= 180:
                raise ValueError("declare a free-field incidence from 0 to 180 degrees")
        elif self.incidence_deg is not None:
            raise ValueError("incidence applies to the free-field reference")


@dataclass(frozen=True)
class CalibrationPath:
    epoch: ScopeEpoch
    channel_id: str
    microphone_id: str
    input_id: str
    format_id: str
    gain_db: Number
    processing_id: str
    gain_controlled: bool = False
    applied_correction_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if type(self.epoch) is not ScopeEpoch or not 1 <= self.epoch.rate_hz <= MAX_SAMPLE_RATE:
            raise ValueError("declare a raw epoch on a supported sample grid")
        if self.epoch.units.strip().lower() == "pa":
            raise ValueError("the calibration path requires raw tap units")
        if self.channel_id not in self.epoch.channel_ids or not all(map(_is_label, (
            self.channel_id, self.microphone_id, self.input_id, self.format_id, self.processing_id,
        ))):
            raise ValueError("identify the microphone, input, format, channel, and processing")
        _finite(self.gain_db, "gain")
        if type(self.gain_controlled) is not bool:
            raise ValueError("declare whether gain control is active")
        _check_ids(self.applied_correction_ids)


@dataclass(frozen=True)
class CalibratorReference:
    calibrator_id: str
    certificate_id: str
    coupler_id: str
    conditions_id: str
    frequency_hz: Fraction
    level_db_spl: Number
    sound_field: SoundField
    applied_correction_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not all(map(_is_label, (self.calibrator_id, self.certificate_id, self.coupler_id, self.conditions_id))):
            raise ValueError("identify the calibrator, certificate, coupler, and conditions")
        if type(self.frequency_hz) is not Fraction or self.frequency_hz <= 0:
            raise ValueError("declare the exact positive calibrator frequency")
        if type(self.sound_field) is not SoundField:
            raise ValueError("declare the effective reference field")
        _finite(self.level_db_spl, "effective calibrator level")
        _check_ids(self.applied_correction_ids)


@dataclass(frozen=True)
class ToneObservation:
    path: CalibrationPath
    reference: CalibratorReference
    interval: FrameInterval
    rms_units: Number
    method: Literal["sine_fit", "band_rms"]
    quality: Literal["qualified", "unsettled", "overload", "incomplete", "poor_seal", "unknown"]
    residual_rms_units: Number | None = None

    def __post_init__(self) -> None:
        if type(self.path) is not CalibrationPath or type(self.reference) is not CalibratorReference:
            raise ValueError("declare a raw path and acoustic reference")
        if type(self.interval) is not FrameInterval or self.interval.start_sample < self.path.epoch.origin_sample:
            raise ValueError("place the tone observation within the capture epoch")
        if self.reference.frequency_hz >= self.path.epoch.rate_hz / 2:
            raise ValueError("the calibration tone must lie below Nyquist")
        if _finite(self.rms_units, "tone RMS") <= 0:
            raise ValueError("the calibration tone RMS must be positive")
        if self.method not in ("sine_fit", "band_rms"):
            raise ValueError("declare the tone RMS estimator")
        if self.quality not in ("qualified", "unsettled", "overload", "incomplete", "poor_seal", "unknown"):
            raise ValueError("declare the tone quality")
        if self.residual_rms_units is not None and _finite(self.residual_rms_units, "residual RMS") < 0:
            raise ValueError("the residual RMS must be nonnegative")


def _check_observation(tone: ToneObservation) -> None:
    if type(tone) is not ToneObservation or tone.quality != "qualified" or tone.path.gain_controlled:
        raise ValueError("use a qualified tone with fixed gain")


@dataclass(frozen=True)
class Calibration:
    calibration_id: str
    tone: ToneObservation
    scalar_band_hz: FrequencyBand | None = None
    band_evidence_id: str | None = None
    pa_per_unit: float = field(init=False)

    def __post_init__(self) -> None:
        if not _is_label(self.calibration_id):
            raise ValueError("declare a calibration identifier")
        _check_observation(self.tone)
        if self.scalar_band_hz is None:
            if self.band_evidence_id is not None:
                raise ValueError("declare the band associated with the evidence")
        else:
            _check_band(self.scalar_band_hz, self.tone.path.epoch.rate_hz)
            if not _is_label(self.band_evidence_id):
                raise ValueError("provide evidence for broadband scalar use")
        # Each physical correction belongs to one stage of the calibration.
        if set(self.tone.path.applied_correction_ids).intersection(self.tone.reference.applied_correction_ids):
            raise ValueError("the tap and reference already share a correction")
        object.__setattr__(self, "pa_per_unit", calibration_gain(
            float(self.tone.reference.level_db_spl), float(self.tone.rms_units),
        ))

    @property
    def supported_band_hz(self) -> FrequencyBand:
        frequency = self.tone.reference.frequency_hz
        return self.scalar_band_hz if self.scalar_band_hz is not None else (frequency, frequency)


def _check_path(calibration: Calibration, path: CalibrationPath, overload: bool) -> None:
    if type(calibration) is not Calibration or type(path) is not CalibrationPath or path != calibration.tone.path:
        raise ValueError("use the calibrated microphone, channel, gain, format, and epoch")
    if type(overload) is not bool or overload:
        raise ValueError("overloaded samples are unavailable for calibrated measurement")


def _scaled_pressure(raw: float, scale: float) -> float:
    pressure = raw * scale
    if not isfinite(pressure) or (pressure == 0.0 and raw != 0):
        raise ValueError("calibrated pressure exceeds the binary64 range")
    return pressure


@dataclass(frozen=True)
class CalibratedWindow:
    capture: CaptureWindow
    calibration: Calibration
    band_hz: FrequencyBand


def calibrate_window(
    calibration: Calibration, *, path: CalibrationPath, capture: CaptureWindow,
    sound_field: SoundField, band_hz: FrequencyBand, pressure_epoch_id: str,
    pressure_origin_sample: int | None = None, overload: bool = False,
) -> CalibratedWindow:
    """Convert one qualified raw channel while preserving its exact sample grid."""
    _check_path(calibration, path, overload)
    if type(capture) is not CaptureWindow or capture.epoch != path.epoch:
        raise ValueError("use the raw capture on this path")
    if type(sound_field) is not SoundField or sound_field != calibration.tone.reference.sound_field:
        raise ValueError("scalar conversion requires the calibrated field and incidence")
    _check_band(band_hz, path.epoch.rate_hz)
    low, high = calibration.supported_band_hz
    if not low <= band_hz[0] <= band_hz[1] <= high:
        raise ValueError("the claimed signal band exceeds the calibration support")
    if not _is_label(pressure_epoch_id) or pressure_epoch_id == path.epoch.epoch_id:
        raise ValueError("declare a distinct pressure epoch")
    origin = capture.start_sample if pressure_origin_sample is None else pressure_origin_sample
    _check_integer(origin, "pressure epoch origin", path.epoch.origin_sample, capture.start_sample)
    index = path.epoch.channel_ids.index(path.channel_id)
    pressures = tuple(_scaled_pressure(x, calibration.pa_per_unit) for x in capture.planes[index])
    epoch = replace(path.epoch, epoch_id=pressure_epoch_id, origin_sample=origin, units="Pa", channel_ids=(path.channel_id,))
    return CalibratedWindow(CaptureWindow(epoch, capture.start_sample, (pressures,)), calibration, band_hz)


def _log_ratio(ratio: Fraction) -> float:
    if Fraction(1, 2) <= ratio <= 2:
        return log1p(float(ratio - 1)) / _LN_10
    exponent = ratio.numerator.bit_length() - ratio.denominator.bit_length()
    mantissa = float(ratio / Fraction(2) ** exponent)
    return exponent * _LOG10_2 + log10(mantissa)


@dataclass(frozen=True)
class DriftReport:
    before: FrameInterval
    after: FrameInterval
    sensitivity_change_db: float
    limit_db: float

    @property
    def scale_change_db(self) -> float:
        return -self.sensitivity_change_db

    @property
    def within_limit(self) -> bool:
        return abs(self.sensitivity_change_db) <= self.limit_db


def compare_checks(before: ToneObservation, after: ToneObservation, *, limit_db: Number) -> DriftReport:
    """Compare stimulus-normalized sensitivity without assigning a change time."""
    _check_observation(before)
    _check_observation(after)
    same_reference = replace(after.reference, level_db_spl=before.reference.level_db_spl) == before.reference
    if before.path != after.path or not same_reference:
        raise ValueError("compare matching paths and acoustic reference conditions")
    if before.interval.end_sample_exclusive > after.interval.start_sample:
        raise ValueError("use ordered, disjoint check intervals")
    limit = _finite(limit_db, "drift limit")
    if limit < 0:
        raise ValueError("the drift limit must be nonnegative")
    raw_change = 20 * _log_ratio(Fraction(after.rms_units) / Fraction(before.rms_units))
    reference_change = _finite(
        Fraction(after.reference.level_db_spl) - Fraction(before.reference.level_db_spl),
        "reference-level change",
    )
    return DriftReport(before.interval, after.interval, _finite(raw_change - reference_change, "drift"), limit)


def _log_spacing(lower: Fraction, upper: Fraction) -> Fraction:
    relative_gap = (upper - lower) / lower
    if relative_gap <= _LOG1P_LINEAR_LIMIT:
        # The error of log1p(x) approximated by x is at most x**2 / 2.
        return relative_gap
    return Fraction(_LN_10 * _log_ratio(upper / lower))


@dataclass(frozen=True)
class ResponseCurve:
    correction_id: str
    revision: str
    calibration_id: str
    sound_field: SoundField
    convention: Literal["forward_db", "inverse_db"]
    points: tuple[tuple[Fraction, Number], ...]

    def __post_init__(self) -> None:
        if not all(map(_is_label, (self.correction_id, self.revision, self.calibration_id))):
            raise ValueError("identify the correction, revision, and calibration anchor")
        if type(self.sound_field) is not SoundField or self.convention not in ("forward_db", "inverse_db"):
            raise ValueError("declare the response field and sign convention")
        if type(self.points) is not tuple or len(self.points) < 2:
            raise ValueError("give at least two ordered response points")
        previous = Fraction(0)
        for point in self.points:
            if type(point) is not tuple or len(point) != 2:
                raise ValueError("use (frequency, level) points")
            frequency, level = point
            if type(frequency) is not Fraction or frequency <= previous:
                raise ValueError("give positive, strictly increasing exact frequencies")
            _finite(level, "response gain")
            previous = frequency

    def correction_db(self, frequency_hz: Fraction) -> float | None:
        if type(frequency_hz) is not Fraction or frequency_hz <= 0:
            raise ValueError("give an exact positive query frequency")
        frequencies = tuple(frequency for frequency, _ in self.points)
        if not frequencies[0] <= frequency_hz <= frequencies[-1]:
            return None
        index = bisect_left(frequencies, frequency_hz)
        high, high_db = self.points[index]
        if frequency_hz == high:
            gain_db = float(high_db)
        else:
            low, low_db = self.points[index - 1]
            from_lower = _log_spacing(low, frequency_hz)
            to_upper = _log_spacing(frequency_hz, high)
            # Keep both weights through the dB blend, including at the ends of the span.
            weighted_gain = to_upper * Fraction(low_db) + from_lower * Fraction(high_db)
            gain_db = float(weighted_gain / (from_lower + to_upper))
        return -gain_db if self.convention == "forward_db" else gain_db


@dataclass(frozen=True)
class CalibratedMagnitude:
    pressure_rms_pa: float
    frequency_hz: Fraction
    sound_field: SoundField
    measurement_band_hz: FrequencyBand
    calibration: Calibration
    response: ResponseCurve | None


def calibrate_magnitude(
    calibration: Calibration, *, path: CalibrationPath, sound_field: SoundField, frequency_hz: Fraction,
    rms_units: Number, measurement_band_hz: FrequencyBand, response: ResponseCurve | None = None,
    overload: bool = False,
) -> CalibratedMagnitude | None:
    """Convert a qualified RMS magnitude at one frequency, with optional response correction."""
    _check_path(calibration, path, overload)
    if type(sound_field) is not SoundField or type(frequency_hz) is not Fraction or frequency_hz <= 0:
        raise ValueError("declare the measurement field and exact positive frequency")
    rms = _finite(rms_units, "measurement RMS")
    if rms < 0:
        raise ValueError("measurement RMS must be nonnegative")
    _check_band(measurement_band_hz, path.epoch.rate_hz)
    if not measurement_band_hz[0] <= frequency_hz <= measurement_band_hz[1]:
        return None
    scale = calibration.pa_per_unit
    if response is None:
        low, high = calibration.supported_band_hz
        if sound_field != calibration.tone.reference.sound_field or not low <= frequency_hz <= high:
            return None
    else:
        if type(response) is not ResponseCurve or response.calibration_id != calibration.calibration_id:
            raise ValueError("anchor the response to the active calibration")
        applied = path.applied_correction_ids + calibration.tone.reference.applied_correction_ids
        if response.correction_id in applied:
            raise ValueError("the response correction was already applied")
        correction = response.correction_db(frequency_hz)
        if sound_field != response.sound_field or correction is None:
            return None
        if correction:
            try:
                scale = 10.0 ** (log10(scale) + correction / 20)
            except OverflowError as exc:
                raise ValueError("corrected scale exceeds the binary64 range") from exc
            if not isfinite(scale) or scale == 0:
                raise ValueError("corrected scale exceeds the binary64 range")
    return CalibratedMagnitude(
        _scaled_pressure(rms, scale), frequency_hz, sound_field, measurement_band_hz, calibration, response,
    )


@dataclass(frozen=True)
class UncertaintyTerm:
    source_id: str
    standard_db: Number | None
    coefficient: Number = 1

    def __post_init__(self) -> None:
        if not _is_label(self.source_id):
            raise ValueError("identify the independent uncertainty source")
        if self.standard_db is not None and _finite(self.standard_db, "standard uncertainty") < 0:
            raise ValueError("standard uncertainty must be nonnegative")
        _finite(self.coefficient, "sensitivity coefficient")


@dataclass(frozen=True)
class CalibrationUncertainty:
    terms: tuple[UncertaintyTerm, ...]
    standard_db: float | None
    expanded_db: float | None
    coverage_factor: float | None
    coverage_basis: str | None


def combine_uncertainty(
    terms: tuple[UncertaintyTerm, ...], *, coverage_factor: Number | None = None, coverage_basis: str | None = None,
) -> CalibrationUncertainty:
    """Sum signed contributions of shared sources, then pool independent source variances."""
    if type(terms) is not tuple or not terms or any(type(term) is not UncertaintyTerm for term in terms):
        raise ValueError("declare at least one uncertainty term")
    factor = None if coverage_factor is None else _finite(coverage_factor, "coverage factor")
    if (factor is None and coverage_basis is not None) or (
        factor is not None and (factor <= 0 or not _is_label(coverage_basis))
    ):
        raise ValueError("give a positive coverage factor with its basis")

    sources: dict[str, Fraction] = {}
    for term in terms:
        if term.coefficient == 0:
            continue
        if term.standard_db is None:
            return CalibrationUncertainty(terms, None, None, factor, coverage_basis)
        contribution = Fraction(term.standard_db) * Fraction(term.coefficient)
        sources[term.source_id] = sources.get(term.source_id, Fraction(0)) + contribution
    contributions = tuple(_finite(value, "source contribution") for value in sources.values())
    combined = _finite(hypot(*contributions), "combined uncertainty")
    expanded = None if factor is None else _finite(Fraction(combined) * Fraction(factor), "expanded uncertainty")
    return CalibrationUncertainty(terms, combined, expanded, factor, coverage_basis)
