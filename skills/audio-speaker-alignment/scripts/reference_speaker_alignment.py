"""Compare coherent speaker settings on declared transfer support."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import sqrt, tau
from typing import Literal

from reference_group_delay import (
    MAX_FREQUENCIES, ExactComplex, Scalar, TransferProvenance, TransferSample,
    _check_grid, _exact, _positive_rate, _rotation,
)
from reference_oscilloscope import _is_label
from reference_transfer_response import TransferEstimate


MAX_POSITIONS = 16
MAX_SETTINGS = 256
MAX_PREDICTIONS = 131_072
QUARTER_TURN = Fraction(1, 4)
EIGHTH_TURN = Fraction(1, 8)
SMALL_TURN = Fraction(1, 2**55)
TWO_PI = Fraction(tau)
BinStatus = Literal["qualified", "missing_position", "missing_bin", "unqualified_branch", "weak_branch"]


@dataclass(frozen=True)
class MeasurementBasis:
    position_id: str
    setup_id: str
    timing_reference: str
    window_id: str
    window_offsets: tuple[int, int]
    sample_rate_hz: Scalar
    units: str

    def __post_init__(self) -> None:
        labels = (self.position_id, self.setup_id, self.timing_reference, self.window_id, self.units)
        if not all(map(_is_label, labels)):
            raise ValueError("position, setup, timing reference, window, and units require labels")
        bounds = self.window_offsets
        if (type(bounds) is not tuple or len(bounds) != 2
                or any(type(edge) is not int for edge in bounds) or bounds[0] >= bounds[1]):
            raise ValueError("specify a nonempty half-open response window on the shared clock")
        object.__setattr__(self, "sample_rate_hz", _positive_rate(self.sample_rate_hz))


@dataclass(frozen=True)
class BranchTrace:
    branch_id: str
    basis: MeasurementBasis
    provenance: TransferProvenance
    reference_sample: int
    samples: tuple[TransferSample, ...]
    advance_samples: Scalar = 0

    def __post_init__(self) -> None:
        if not _is_label(self.branch_id) or type(self.basis) is not MeasurementBasis:
            raise ValueError("the branch needs an identity and a measurement basis")
        if type(self.provenance) is not TransferProvenance:
            raise ValueError("the branch needs observed transfer provenance")
        reference_start, reference_end = self.provenance.reference_interval
        if type(self.reference_sample) is not int or not reference_start <= self.reference_sample < reference_end:
            raise ValueError("the timing anchor must be in the observed reference interval")
        observed_start, observed_end = self.provenance.measurement_interval
        window_start, window_end = self.basis.window_offsets
        if not (observed_start <= self.reference_sample + window_start
                and self.reference_sample + window_end <= observed_end):
            raise ValueError("the measured response must cover the declared window")
        if (type(self.samples) is not tuple or len(self.samples) > MAX_FREQUENCIES
                or any(type(point) is not TransferSample for point in self.samples)):
            raise ValueError("the trace needs bounded transfer samples")
        _check_grid(tuple(point.frequency_hz for point in self.samples), self.basis.sample_rate_hz)
        object.__setattr__(self, "advance_samples", _exact(self.advance_samples, "stored advance"))


def _require_common_basis(first: BranchTrace, second: BranchTrace) -> None:
    a, b = first.provenance, second.provenance
    if (first.basis != second.basis or a.reference_tap != b.reference_tap
            or a.measurement_tap != b.measurement_tap or a.clock_domain != b.clock_domain):
        raise ValueError("paired traces must share the timing reference, taps, window, and setup")


@dataclass(frozen=True)
class PositionPair:
    a: BranchTrace
    b: BranchTrace

    def __post_init__(self) -> None:
        if type(self.a) is not BranchTrace or type(self.b) is not BranchTrace:
            raise ValueError("a position needs two measured branch traces")
        _require_common_basis(self.a, self.b)
        if self.a.branch_id == self.b.branch_id:
            raise ValueError("the pair must identify distinct branches")


@dataclass(frozen=True)
class AlignmentSetting:
    delay_a_samples: Scalar = 0
    delay_b_samples: Scalar = 0
    polarity_b: int = 1

    def __post_init__(self) -> None:
        for field in ("delay_a_samples", "delay_b_samples"):
            delay = _exact(getattr(self, field), field)
            if delay < 0:
                raise ValueError("added delays must be nonnegative")
            object.__setattr__(self, field, delay)
        if type(self.polarity_b) is not int or self.polarity_b not in (-1, 1):
            raise ValueError("B polarity must be +1 or -1")


def _gain_pair(gains: tuple[Scalar, Scalar]) -> tuple[Fraction, Fraction]:
    if type(gains) is not tuple or len(gains) != 2:
        raise ValueError("provide two fixed positive gain multipliers")
    a, b = (_exact(value, "linear gain") for value in gains)
    if a <= 0 or b <= 0:
        raise ValueError("gain multipliers must be positive")
    return a, b


@dataclass(frozen=True)
class AlignmentProfile:
    positions: tuple[str, ...]
    frequencies_hz: tuple[Scalar, ...]
    sample_rate_hz: Scalar
    gains: tuple[Scalar, Scalar]
    delay_step_samples: Scalar
    maximum_delay_samples: Scalar
    minimum_branch_magnitude: Scalar = 0
    score_tolerance: Scalar = Fraction(1, 10**12)

    def __post_init__(self) -> None:
        if (type(self.positions) is not tuple or not 1 <= len(self.positions) <= MAX_POSITIONS
                or not all(map(_is_label, self.positions)) or len(set(self.positions)) != len(self.positions)):
            raise ValueError("declare distinct required positions")
        if type(self.frequencies_hz) is not tuple or not 1 <= len(self.frequencies_hz) <= MAX_FREQUENCIES:
            raise ValueError("declare a bounded nonempty frequency grid")
        rate = _positive_rate(self.sample_rate_hz)
        grid = tuple(_exact(value, "frequency") for value in self.frequencies_hz)
        _check_grid(grid, rate)
        if grid[0] <= 0:
            raise ValueError("the alignment band must use positive frequencies")
        step = _exact(self.delay_step_samples, "delay step")
        budget = _exact(self.maximum_delay_samples, "delay budget")
        floor = _exact(self.minimum_branch_magnitude, "minimum branch magnitude")
        tolerance = _exact(self.score_tolerance, "score tolerance")
        if step <= 0 or budget < 0 or floor < 0 or not 0 <= tolerance <= 1:
            raise ValueError("invalid delay step, budget, branch floor, or score tolerance")
        object.__setattr__(self, "sample_rate_hz", rate)
        object.__setattr__(self, "frequencies_hz", grid)
        object.__setattr__(self, "gains", _gain_pair(self.gains))
        object.__setattr__(self, "delay_step_samples", step)
        object.__setattr__(self, "maximum_delay_samples", budget)
        object.__setattr__(self, "minimum_branch_magnitude", floor)
        object.__setattr__(self, "score_tolerance", tolerance)


@dataclass(frozen=True)
class BinPrediction:
    frequency_hz: Fraction
    status: BinStatus
    response: TransferEstimate | None = None
    power_fraction: float | None = None


@dataclass(frozen=True)
class PositionPrediction:
    position_id: str
    measured_pair: PositionPair | None
    bins: tuple[BinPrediction, ...]

    @property
    def weakest_supported_bin(self) -> BinPrediction | None:
        return min((point for point in self.bins if point.power_fraction is not None),
                   key=lambda point: point.power_fraction, default=None)


@dataclass(frozen=True)
class CandidatePrediction:
    profile: AlignmentProfile
    setting: AlignmentSetting
    positions: tuple[PositionPrediction, ...]
    worst_power_fraction: float | None

    @property
    def added_delays_seconds(self) -> tuple[Fraction, Fraction]:
        rate = self.profile.sample_rate_hz
        return self.setting.delay_a_samples / rate, self.setting.delay_b_samples / rate


@dataclass(frozen=True)
class AlignmentComparison:
    candidates: tuple[CandidatePrediction, ...]
    contenders: tuple[CandidatePrediction, ...]

    @property
    def status(self) -> Literal["ranked", "insufficient_support"]:
        return "ranked" if self.contenders else "insufficient_support"


@dataclass(frozen=True)
class ResidualBin:
    frequency_hz: Fraction
    predicted: TransferEstimate | None
    observed: TransferEstimate | None
    residual: TransferEstimate | None


def _rotate(value: ExactComplex, cycles: Fraction) -> ExactComplex:
    # Preserve tiny phase terms near an axis before multiplying by path levels.
    offset = (cycles + EIGHTH_TURN) % QUARTER_TURN - EIGHTH_TURN
    if 0 < abs(offset) <= SMALL_TURN:
        axis_real, axis_imag = _rotation(cycles - offset)
        angle = TWO_PI * offset
        cosine, minus_sine = axis_real + axis_imag * angle, axis_imag - axis_real * angle
    else:
        cosine, minus_sine = _rotation(cycles)
    real, imag = value
    return real * cosine - imag * minus_sine, real * minus_sine + imag * cosine


@dataclass(frozen=True)
class _PreparedBin:
    frequency_hz: Fraction
    status: BinStatus
    a: ExactComplex | None = None
    b: ExactComplex | None = None
    in_phase_power: Fraction | None = None


def _prepare_position(pair: PositionPair | None, profile: AlignmentProfile) -> tuple[_PreparedBin, ...]:
    if pair is None:
        return tuple(_PreparedBin(hz, "missing_position") for hz in profile.frequencies_hz)
    a_by_frequency = {point.frequency_hz: point for point in pair.a.samples}
    b_by_frequency = {point.frequency_hz: point for point in pair.b.samples}
    gain_a, gain_b = profile.gains
    floor = profile.minimum_branch_magnitude**2
    prepared = []
    for hz in profile.frequencies_hz:
        a, b = a_by_frequency.get(hz), b_by_frequency.get(hz)
        if a is None or b is None:
            prepared.append(_PreparedBin(hz, "missing_bin"))
        elif not a.usable or not b.usable:
            prepared.append(_PreparedBin(hz, "unqualified_branch"))
        else:
            path_a = a.real * gain_a, a.imag * gain_a
            path_b = b.real * gain_b, b.imag * gain_b
            weaker, stronger = sorted((TransferEstimate(*path_a).magnitude_squared,
                                       TransferEstimate(*path_b).magnitude_squared))
            if weaker == 0 or weaker < floor:
                prepared.append(_PreparedBin(hz, "weak_branch"))
            else:
                # Scale before taking square roots. Keep this denominator fixed across settings.
                relative_amplitude = 1.0 + sqrt(float(weaker / stronger))
                in_phase_power = stronger * Fraction(relative_amplitude**2)
                prepared.append(_PreparedBin(hz, "qualified", path_a, path_b, in_phase_power))
    return tuple(prepared)


def _predict_position(
    label: str, pair: PositionPair | None, prepared: tuple[_PreparedBin, ...],
    setting: AlignmentSetting, rate: Fraction,
) -> PositionPrediction:
    if pair is None:
        return PositionPrediction(label, None, tuple(BinPrediction(point.frequency_hz, point.status)
                                                     for point in prepared))
    delay_a = pair.a.advance_samples + setting.delay_a_samples
    delay_b = pair.b.advance_samples + setting.delay_b_samples
    points = []
    for point in prepared:
        hz = point.frequency_hz
        if point.status != "qualified":
            points.append(BinPrediction(hz, point.status))
            continue
        a_real, a_imag = _rotate(point.a, hz * delay_a / rate)
        b_real, b_imag = _rotate(point.b, hz * delay_b / rate)
        response = TransferEstimate(a_real + setting.polarity_b * b_real, a_imag + setting.polarity_b * b_imag)
        power_fraction = min(1.0, float(response.magnitude_squared / point.in_phase_power))
        points.append(BinPrediction(hz, "qualified", response, power_fraction))
    return PositionPrediction(label, pair, tuple(points))


def compare_alignments(
    measurements: tuple[PositionPair, ...], settings: tuple[AlignmentSetting, ...], *,
    profile: AlignmentProfile,
) -> AlignmentComparison:
    """Rank a finite set of delay and polarity settings at the fixed gain pair."""
    if type(profile) is not AlignmentProfile:
        raise ValueError("an AlignmentProfile is required")
    if type(measurements) is not tuple or len(measurements) > MAX_POSITIONS:
        raise ValueError("supply a bounded tuple of measured positions")
    if (type(settings) is not tuple or not 1 <= len(settings) <= MAX_SETTINGS
            or any(type(setting) is not AlignmentSetting for setting in settings)
            or len(set(settings)) != len(settings)):
        raise ValueError("supply a bounded tuple of distinct settings")
    if len(settings) * len(profile.positions) * len(profile.frequencies_hz) > MAX_PREDICTIONS:
        raise ValueError("the requested comparison exceeds the offline work limit")
    for setting in settings:
        for delay in (setting.delay_a_samples, setting.delay_b_samples):
            if delay > profile.maximum_delay_samples or delay % profile.delay_step_samples:
                raise ValueError("each added delay must fit the budget and control step")

    by_position = {}
    shared_path = None
    for pair in measurements:
        if type(pair) is not PositionPair:
            raise ValueError("each measured position requires a PositionPair")
        a, b = pair.a, pair.b
        basis = a.basis
        label = basis.position_id
        if label not in profile.positions or label in by_position or basis.sample_rate_hz != profile.sample_rate_hz:
            raise ValueError("each measured position must occur once on the declared rate")
        identity = (a.branch_id, b.branch_id, basis.setup_id, basis.units, a.provenance.reference_tap)
        if shared_path is not None and identity != shared_path:
            raise ValueError("positions must use the same branches, gain setup, units, and reference tap")
        shared_path = identity
        by_position[label] = pair
    inputs = tuple(
        (label, by_position.get(label), _prepare_position(by_position.get(label), profile))
        for label in profile.positions
    )
    complete = all(point.status == "qualified" for _, _, points in inputs for point in points)
    candidates = []
    for setting in settings:
        positions = tuple(_predict_position(label, pair, points, setting, profile.sample_rate_hz)
                          for label, pair, points in inputs)
        worst = min(position.weakest_supported_bin.power_fraction for position in positions) if complete else None
        candidates.append(CandidatePrediction(profile, setting, positions, worst))
    if not complete:
        return AlignmentComparison(tuple(candidates), ())
    best = max(Fraction(candidate.worst_power_fraction) for candidate in candidates)
    contenders = tuple(candidate for candidate in candidates
                       if best - Fraction(candidate.worst_power_fraction) <= profile.score_tolerance)
    return AlignmentComparison(tuple(candidates), contenders)


def compare_combined(
    candidate: CandidatePrediction, measured: BranchTrace, *,
    applied_setting: AlignmentSetting, applied_gains: tuple[Scalar, Scalar],
) -> tuple[ResidualBin, ...]:
    """Compare the observed combined trace on the original timing reference."""
    if type(candidate) is not CandidatePrediction or type(measured) is not BranchTrace:
        raise ValueError("supply a predicted setting and a measured combined trace")
    if applied_setting != candidate.setting or _gain_pair(applied_gains) != candidate.profile.gains:
        raise ValueError("the observed controls must match the predicted controls")
    position = next((item for item in candidate.positions if item.position_id == measured.basis.position_id), None)
    if position is None or position.measured_pair is None:
        raise ValueError("the measured receiver must identify a predicted position")
    _require_common_basis(position.measured_pair.a, measured)
    observed = {point.frequency_hz: point for point in measured.samples}
    output = []
    for point in position.bins:
        hz = point.frequency_hz
        sample = observed.get(hz)
        corrected = residual = None
        if sample is not None and sample.usable:
            cycles = hz * measured.advance_samples / measured.basis.sample_rate_hz
            corrected = TransferEstimate(*_rotate((sample.real, sample.imag), cycles))
            if point.response is not None:
                residual = TransferEstimate(corrected.real - point.response.real, corrected.imag - point.response.imag)
        output.append(ResidualBin(hz, point.response, corrected, residual))
    return tuple(output)
