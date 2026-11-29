"""Offline checks for a real LPC model, supplied roots, and its sampled envelope."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import atan, gcd, lcm, log, log1p, pi
from typing import Literal

from reference_group_delay import MAX_FREQUENCIES, ExactComplex, Scalar, _check_grid, _exact, _positive_rate, _rotation
from reference_oscilloscope import _is_label
from reference_tuning_analysis import TuningSupport


MAX_ORDER = 16
PI = Fraction(pi)
LOG_TWO = Fraction(log(2))
SMALL_RATIO = Fraction(1, 2**52)

FitStatus = Literal["qualified", "low_level", "sparse_excitation", "ill_conditioned", "unassessed"]
FrameStatus = Literal["model_only", "frame_not_ready", "insufficient_fit_support"] | FitStatus
RootIssue = Literal["root_count_mismatch", "root_residual", "coefficient_mismatch", "unpaired_roots"]
ModelStatus = Literal[
    "verified", "invalid_root_set", "unstable_model", "marginal_model", "coefficient_stability_failed",
]
PoleStatus = Literal[
    "zero_root", "unstable_radius", "unit_radius", "real_root", "lower_conjugate",
    "outside_frequency_bounds", "outside_bandwidth_bounds", "within_bounds",
]


@dataclass(frozen=True)
class LPCModel:
    coefficients: tuple[Scalar, ...]
    analysis_rate_hz: Scalar
    ceiling_hz: Scalar

    def __post_init__(self) -> None:
        values = self.coefficients
        if type(values) not in (list, tuple) or not 2 <= len(values) <= MAX_ORDER + 1:
            raise ValueError(f"LPC order must be in [1, {MAX_ORDER}]")
        coefficients = tuple(_exact(value, "LPC coefficient") for value in values)
        leading = coefficients[0]
        if not leading:
            raise ValueError("leading LPC coefficient must be nonzero")
        rate = _positive_rate(self.analysis_rate_hz)
        ceiling = _exact(self.ceiling_hz, "analysis ceiling")
        if not 0 < 2 * ceiling <= rate:
            raise ValueError("analysis ceiling must be positive and at most Nyquist")
        object.__setattr__(self, "coefficients", tuple(value / leading for value in coefficients))
        object.__setattr__(self, "analysis_rate_hz", rate)
        object.__setattr__(self, "ceiling_hz", ceiling)

    @property
    def order(self) -> int:
        return len(self.coefficients) - 1


@dataclass(frozen=True)
class FormantProfile:
    frequency_bounds_hz: tuple[Scalar, Scalar]
    bandwidth_bounds_hz: tuple[Scalar, Scalar]
    root_tolerance: Scalar

    def __post_init__(self) -> None:
        for name in ("frequency_bounds_hz", "bandwidth_bounds_hz"):
            bounds = getattr(self, name)
            if type(bounds) not in (list, tuple) or len(bounds) != 2:
                raise ValueError(f"{name} must contain two limits")
            low, high = (_exact(value, name) for value in bounds)
            if not 0 <= low <= high or high <= 0:
                raise ValueError(f"{name} must have ordered nonnegative limits and a positive upper limit")
            object.__setattr__(self, name, (low, high))
        tolerance = _exact(self.root_tolerance, "root tolerance")
        if not 0 <= tolerance < 1:
            raise ValueError("root tolerance must be in [0, 1)")
        object.__setattr__(self, "root_tolerance", tolerance)


@dataclass(frozen=True)
class LPCFrameEvidence:
    support: TuningSupport
    channel_id: str
    input_rate_hz: Scalar
    resampling: str
    window: str
    pre_emphasis: str
    estimator: str
    fit_status: FitStatus

    def __post_init__(self) -> None:
        if type(self.support) is not TuningSupport:
            raise ValueError("LPC frame evidence requires sample support")
        if not _is_label(self.channel_id) or self.channel_id not in self.support.epoch.channel_ids:
            raise ValueError("the LPC channel must belong to the analysis epoch")
        if not all(map(_is_label, (self.resampling, self.window, self.pre_emphasis, self.estimator))):
            raise ValueError("label the resampling, window, pre-emphasis, and estimator")
        if self.fit_status not in ("qualified", "low_level", "sparse_excitation", "ill_conditioned", "unassessed"):
            raise ValueError("unknown LPC fit status")
        object.__setattr__(self, "input_rate_hz", _positive_rate(self.input_rate_hz))


@dataclass(frozen=True)
class PoleRoot:
    real: Scalar
    imag: Scalar = 0

    def __post_init__(self) -> None:
        object.__setattr__(self, "real", _exact(self.real, "root real part"))
        object.__setattr__(self, "imag", _exact(self.imag, "root imaginary part"))

    @property
    def radius_squared(self) -> Fraction:
        return self.real**2 + self.imag**2


@dataclass(frozen=True)
class PoleEvidence:
    root: PoleRoot
    radius_squared: Fraction
    scaled_residual: Fraction
    status: PoleStatus
    frequency_hz: Fraction | None = None
    damping_bandwidth_hz: Fraction | None = None


@dataclass(frozen=True)
class FormantAnalysis:
    model: LPCModel
    profile: FormantProfile
    solver_id: str
    frame: LPCFrameEvidence | None
    frame_status: FrameStatus
    model_status: ModelStatus
    root_issues: tuple[RootIssue, ...]
    coefficient_error: Fraction | None
    poles: tuple[PoleEvidence, ...]
    candidates: tuple[PoleEvidence, ...]


@dataclass(frozen=True)
class EnvelopePoint:
    frequency_hz: Fraction
    unit_gain_power: Fraction | None


def _multiply(left: ExactComplex, right: ExactComplex) -> ExactComplex:
    a, b = left
    c, d = right
    return a * c - b * d, a * d + b * c


def _residual(coefficients: tuple[Fraction, ...], root: PoleRoot) -> Fraction:
    real = scale = coefficients[0]
    imag = Fraction(0)
    root_parts = (root.real, root.imag)
    norm = abs(root.real) + abs(root.imag)
    for coefficient in coefficients[1:]:
        real, imag = _multiply((real, imag), root_parts)
        real += coefficient
        scale = scale * norm + abs(coefficient)
    return (abs(real) + abs(imag)) / scale if scale else Fraction(0)


def _coefficient_error(coefficients: tuple[Fraction, ...], roots: tuple[PoleRoot, ...]) -> Fraction:
    """Compare the full product, including root multiplicities."""
    zero = (Fraction(0), Fraction(0))
    product = [(Fraction(1), Fraction(0))]
    for root in roots:
        factor = (-root.real, -root.imag)
        shifted = [zero] + [_multiply(coefficient, factor) for coefficient in product]
        product = [
            (real + add_real, imag + add_imag)
            for (real, imag), (add_real, add_imag) in zip(product + [zero], shifted, strict=True)
        ]
    return max(
        abs(real - expected) + abs(imag)
        for (real, imag), expected in zip(product, coefficients, strict=True)
    ) / max(map(abs, coefficients))


def _paired(roots: tuple[PoleRoot, ...], tolerance: Fraction) -> bool:
    upper = [root for root in roots if root.imag > 0]
    lower = [root for root in roots if root.imag < 0]
    if len(upper) != len(lower):
        return False
    options = [
        [
            index for index, other in enumerate(lower)
            if abs(root.real - other.real) + abs(root.imag + other.imag)
            <= tolerance * max(1, abs(root.real) + root.imag, abs(other.real) - other.imag)
        ]
        for root in upper
    ]
    assigned: dict[int, int] = {}

    def match(index: int, visited: set[int]) -> bool:
        # Move an earlier match if two upper roots can use the same partner.
        for partner in options[index]:
            if partner in visited:
                continue
            visited.add(partner)
            if partner not in assigned or match(assigned[partner], visited):
                assigned[partner] = index
                return True
        return False

    return all(match(index, set()) for index in range(len(upper)))


def _strictly_stable(coefficients: tuple[Fraction, ...]) -> bool:
    """Use a real Schur reduction on the represented coefficient values."""
    denominator = lcm(*(value.denominator for value in coefficients))
    polynomial = [int(value * denominator) for value in coefficients]
    while len(polynomial) > 1:
        leading, trailing = polynomial[0], polynomial[-1]
        if abs(trailing) >= abs(leading):
            return False
        reduced = [
            leading * value - trailing * reverse
            for value, reverse in zip(polynomial[:-1], reversed(polynomial[1:]), strict=True)
        ]
        divisor = gcd(*reduced)
        polynomial = [value // divisor for value in reduced]
    return True


def _angle(root: PoleRoot) -> Fraction:
    # Keep a small offset from an axis when restoring the quadrant.
    real, imag = root.real, root.imag
    horizontal = abs(real)
    ratio = min(horizontal, imag) / max(horizontal, imag)
    angle = ratio if ratio <= SMALL_RATIO else Fraction(atan(float(ratio)))
    if imag > horizontal:
        angle = PI / 2 - angle
    return angle if real >= 0 else PI - angle


def _negative_log(square: Fraction) -> Fraction:
    gap = 1 - square
    if gap <= SMALL_RATIO:
        return gap
    if square >= Fraction(1, 2):
        return Fraction(-log1p(-float(gap)))
    # Scale before taking the logarithm. The original square can underflow.
    exponent = square.numerator.bit_length() - square.denominator.bit_length()
    mantissa = square * (1 << -exponent)
    return -exponent * LOG_TWO - Fraction(log(float(mantissa)))


def _pole_evidence(model: LPCModel, root: PoleRoot, profile: FormantProfile) -> PoleEvidence:
    square = root.radius_squared
    residual = _residual(model.coefficients, root)
    if not square:
        return PoleEvidence(root, square, residual, "zero_root")
    if square > 1:
        return PoleEvidence(root, square, residual, "unstable_radius")
    if square == 1:
        return PoleEvidence(root, square, residual, "unit_radius")
    if not root.imag:
        return PoleEvidence(root, square, residual, "real_root")
    if root.imag < 0:
        return PoleEvidence(root, square, residual, "lower_conjugate")

    factor = model.analysis_rate_hz / (2 * PI)
    frequency = _angle(root) * factor
    bandwidth = _negative_log(square) * factor
    low_frequency, high_frequency = profile.frequency_bounds_hz
    low_bandwidth, high_bandwidth = profile.bandwidth_bounds_hz
    if not low_frequency <= frequency <= high_frequency:
        status = "outside_frequency_bounds"
    elif not low_bandwidth <= bandwidth <= high_bandwidth:
        status = "outside_bandwidth_bounds"
    else:
        status = "within_bounds"
    return PoleEvidence(root, square, residual, status, frequency, bandwidth)


def _frame_status(model: LPCModel, frame: LPCFrameEvidence | None) -> FrameStatus:
    if frame is None:
        return "model_only"
    if type(frame) is not LPCFrameEvidence or frame.support.epoch.rate_hz != model.analysis_rate_hz:
        raise ValueError("frame evidence must use the LPC analysis rate")
    support = frame.support
    if support.ready_sample_exclusive is None:
        return "frame_not_ready"
    if support.end_sample_exclusive - support.start_sample <= model.order:
        return "insufficient_fit_support"
    return frame.fit_status


def analyze_formants(
    model: LPCModel, roots: tuple[PoleRoot, ...], profile: FormantProfile, *,
    solver_id: str, frame: LPCFrameEvidence | None = None,
) -> FormantAnalysis:
    """Verify a root solver result and give one candidate per eligible conjugate pair."""
    if type(model) is not LPCModel or type(profile) is not FormantProfile:
        raise ValueError("supply an LPC model and candidate profile")
    if profile.frequency_bounds_hz[1] > model.ceiling_hz:
        raise ValueError("candidate frequency bounds must lie within the analysis ceiling")
    if (type(roots) not in (tuple, list) or len(roots) > MAX_ORDER
            or any(type(root) is not PoleRoot for root in roots)):
        raise ValueError(f"supply at most {MAX_ORDER} ordered root records")
    if not _is_label(solver_id):
        raise ValueError("identify the root source or solver")
    roots = tuple(roots)
    frame_status = _frame_status(model, frame)
    poles = tuple(_pole_evidence(model, root, profile) for root in roots)

    issues: list[RootIssue] = []
    coefficient_error = None
    if len(roots) == model.order:
        coefficient_error = _coefficient_error(model.coefficients, roots)
        if coefficient_error > profile.root_tolerance:
            issues.append("coefficient_mismatch")
    else:
        issues.append("root_count_mismatch")
    if any(pole.scaled_residual > profile.root_tolerance for pole in poles):
        issues.append("root_residual")
    if not _paired(roots, profile.root_tolerance):
        issues.append("unpaired_roots")

    if issues:
        model_status = "invalid_root_set"
    elif any(pole.radius_squared > 1 for pole in poles):
        model_status = "unstable_model"
    elif any(pole.radius_squared == 1 for pole in poles):
        model_status = "marginal_model"
    elif not _strictly_stable(model.coefficients):
        model_status = "coefficient_stability_failed"
    else:
        model_status = "verified"

    candidates = ()
    if model_status == "verified" and frame_status in ("model_only", "qualified"):
        candidates = tuple(sorted(
            (pole for pole in poles if pole.status == "within_bounds"),
            key=lambda pole: (pole.frequency_hz, pole.damping_bandwidth_hz),
        ))
    return FormantAnalysis(
        model, profile, solver_id, frame, frame_status, model_status,
        tuple(issues), coefficient_error, poles, candidates,
    )


def sample_envelope(model: LPCModel, frequencies_hz: tuple[Scalar, ...]) -> tuple[EnvelopePoint, ...]:
    """Sample the complete unit-gain all-pole power independently of the roots."""
    if type(model) is not LPCModel:
        raise ValueError("envelope sampling requires an LPC model")
    if type(frequencies_hz) not in (tuple, list) or not 1 <= len(frequencies_hz) <= MAX_FREQUENCIES:
        raise ValueError(f"supply 1 to {MAX_FREQUENCIES} envelope frequencies")
    grid = tuple(_exact(value, "envelope frequency") for value in frequencies_hz)
    _check_grid(grid, model.analysis_rate_hz)
    points = []
    for frequency in grid:
        turns = frequency / model.analysis_rate_hz
        real, imag = Fraction(0), Fraction(0)
        for index, coefficient in enumerate(model.coefficients):
            cosine, minus_sine = _rotation(index * turns)
            real += coefficient * cosine
            imag += coefficient * minus_sine
        square = real * real + imag * imag
        points.append(EnvelopePoint(frequency, 1 / square if square else None))
    return tuple(points)
