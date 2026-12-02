"""Covariance propagation for bounded, ordered linear measurement budgets."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from sys import float_info
from typing import Literal, Optional, cast

from reference_validation import Real, _finite_number, _label
from reference_stereo_correlation import _sqrt_binary64


MAX_INPUTS = 32
_MAX_ROOT_SQUARED = Fraction(float_info.max)**2
Covariance = tuple[tuple[Optional[Real], ...], ...]
RationalCovariance = tuple[tuple[Optional[Fraction], ...], ...]
CompleteCovariance = tuple[tuple[Fraction, ...], ...]


def _as_fraction(value: Real, field: str) -> Fraction:
    if not _finite_number(value):
        raise ValueError(f"{field} must be a finite real number")
    return Fraction(value)


@dataclass(frozen=True)
class LinearInput:
    name: str
    unit: str
    sensitivity: Real

    def __post_init__(self) -> None:
        if not _label(self.name) or not _label(self.unit):
            raise ValueError("identify the input and its unit")
        object.__setattr__(self, "sensitivity", _as_fraction(self.sensitivity, "sensitivity"))


@dataclass(frozen=True)
class Coverage:
    factor: Real
    basis: str

    def __post_init__(self) -> None:
        factor = _as_fraction(self.factor, "coverage factor")
        if factor <= 0 or not _label(self.basis):
            raise ValueError("give a positive coverage factor and state its basis")
        object.__setattr__(self, "factor", factor)


@dataclass(frozen=True)
class LinearUncertainty:
    inputs: tuple[LinearInput, ...]
    covariance: RationalCovariance
    output_unit: str
    coverage: Coverage | None
    missing_covariances: tuple[tuple[str, str], ...]
    variance: Fraction | None = None
    standard_uncertainty: float | None = None
    expanded_uncertainty: float | None = None

    @property
    def status(self) -> Literal["evaluated", "incomplete_covariance"]:
        return "incomplete_covariance" if self.missing_covariances else "evaluated"


def _covariance_entries(covariance: Covariance, size: int) -> RationalCovariance:
    if (type(covariance) is not tuple or len(covariance) != size
            or any(type(row) is not tuple or len(row) != size for row in covariance)):
        raise ValueError("use a square covariance matrix in the declared input order")

    matrix = tuple(tuple(None if v is None else _as_fraction(v, "covariance")
                         for v in row) for row in covariance)
    diagonal = tuple(row[i] for i, row in enumerate(matrix))
    if any(value is not None and value < 0 for value in diagonal):
        raise ValueError("input variances must be nonnegative")
    for i, row in enumerate(matrix):
        vi = diagonal[i]
        for j in range(i + 1, size):
            cij = row[j]
            vj = diagonal[j]
            if cij != matrix[j][i]:
                raise ValueError("covariance must be symmetric, including missing entries")
            if cij is None:
                continue
            if (cij and (vi == 0 or vj == 0)) or (
                vi is not None and vj is not None and cij**2 > vi * vj
            ):
                raise ValueError("covariance is not positive semidefinite")
    return matrix


def _check_positive_semidefinite(matrix: CompleteCovariance) -> None:
    """Use Schur complements on the upper triangle of the complete matrix."""
    upper = [list(row) for row in matrix]
    size = len(upper)
    for k in range(size):
        row = upper[k]
        pivot = row[k]
        if pivot < 0 or (pivot == 0 and any(row[k + 1:])):
            raise ValueError("covariance is not positive semidefinite")
        if pivot == 0:
            continue
        for i in range(k + 1, size):
            ratio = row[i] / pivot
            for j in range(i, size):
                upper[i][j] -= ratio * row[j]


def _uncertainty_root(square: Fraction, field: str) -> float:
    if square > _MAX_ROOT_SQUARED:
        raise ValueError(f"{field} exceeds binary64 range")
    value = _sqrt_binary64(square)
    if square and value == 0:
        raise ValueError(f"positive {field} rounds to zero in binary64")
    return value


def propagate_linear_uncertainty(
    inputs: tuple[LinearInput, ...], covariance: Covariance, *,
    output_unit: str, coverage: Coverage | None = None,
) -> LinearUncertainty:
    """Propagate a supplied complete covariance, retaining missing-entry evidence."""
    if (type(inputs) is not tuple or not 1 <= len(inputs) <= MAX_INPUTS
            or any(type(term) is not LinearInput for term in inputs)):
        raise ValueError(f"declare 1 to {MAX_INPUTS} ordered linear inputs")
    if len({term.name for term in inputs}) != len(inputs):
        raise ValueError("input names must be unique")
    if not _label(output_unit) or (coverage is not None and type(coverage) is not Coverage):
        raise ValueError("identify the output unit and give a coverage declaration when used")

    matrix = _covariance_entries(covariance, len(inputs))
    missing = tuple(
        (term.name, inputs[j].name)
        for i, term in enumerate(inputs)
        for j in range(i, len(inputs))
        if matrix[i][j] is None
    )
    if missing:
        return LinearUncertainty(inputs, matrix, output_unit, coverage, missing)

    complete = cast(CompleteCovariance, matrix)
    _check_positive_semidefinite(complete)
    sensitivities = tuple(term.sensitivity for term in inputs)
    variance = sum(
        (a * cij * b for a, row in zip(sensitivities, complete) for cij, b in zip(row, sensitivities)),
        Fraction(0),
    )
    standard = _uncertainty_root(variance, "standard uncertainty")
    expanded = None
    if coverage is not None:
        expanded = _uncertainty_root(coverage.factor**2 * variance, "expanded uncertainty")
    return LinearUncertainty(inputs, matrix, output_unit, coverage, (), variance, standard, expanded)
