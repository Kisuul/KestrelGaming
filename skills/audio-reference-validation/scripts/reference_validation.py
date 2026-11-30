"""Compare declared audio validation checkpoints in their declared order."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from math import copysign, isfinite, isnan
from typing import Literal, Union


MAX_CHECKPOINTS = 256
MAX_COMPONENTS = 1024
Real = Union[int, float, Fraction]
Atom = Union[bool, int, float, Fraction, str]
Status = Literal["passed", "failed", "not_run"]
IssueKind = Literal["missing", "not_run", "state", "shape", "type", "exact", "nonfinite", "tolerance"]


def _label(value: object) -> bool:
    return type(value) is str and bool(value.strip())


def _finite_number(value: object) -> bool:
    return type(value) in (int, Fraction) or (type(value) is float and isfinite(value))


@dataclass(frozen=True)
class Tolerance:
    """Additive absolute allowance plus a relative allowance at the reference."""

    absolute: Real
    relative: Real

    def __post_init__(self) -> None:
        for name, value in (("absolute", self.absolute), ("relative", self.relative)):
            if not _finite_number(value) or value < 0:
                raise ValueError(f"{name} allowance must be finite and nonnegative")
            object.__setattr__(self, name, Fraction(value))


@dataclass(frozen=True)
class MeasurementState:
    status: Literal["unavailable", "not_run"]
    reason: str

    def __post_init__(self) -> None:
        if self.status not in ("unavailable", "not_run") or not _label(self.reason):
            raise ValueError("identify an unavailable or unexecuted state and give its reason")


Expected = Union[Atom, tuple[Atom, ...], MeasurementState]


@dataclass(frozen=True)
class Checkpoint:
    name: str
    expected: Expected
    tolerance: Tolerance | None = None

    def __post_init__(self) -> None:
        if not _label(self.name):
            raise ValueError("give each checkpoint a name")
        if self.tolerance is not None and type(self.tolerance) is not Tolerance:
            raise ValueError("supply a tolerance or use an exact comparison")
        if type(self.expected) is MeasurementState:
            if self.expected.status != "unavailable" or self.tolerance is not None:
                raise ValueError("only a reasoned unavailable state can be an expected state")
            return

        values = self.expected if type(self.expected) is tuple else (self.expected,)
        if len(values) > MAX_COMPONENTS:
            raise ValueError(f"allow at most {MAX_COMPONENTS} components per checkpoint")
        if self.tolerance is not None:
            if not all(map(_finite_number, values)):
                raise ValueError("finite comparison requires finite real reference values")
        elif any(type(value) not in (bool, int, float, Fraction, str)
                 or (type(value) is float and isnan(value)) for value in values):
            raise ValueError("exact comparison requires supported scalars in a flat checkpoint")


@dataclass(frozen=True)
class Divergence:
    checkpoint: str
    kind: IssueKind
    expected: object
    observed: object
    component: int | None = None
    absolute_error: Fraction | None = None
    allowance: Fraction | None = None


@dataclass(frozen=True)
class ValidationResult:
    status: Status
    matched_checkpoints: tuple[str, ...]
    first_divergence: Divergence | None = None


def _exact_equal(expected: Atom, observed: object) -> bool:
    if expected != observed:
        return False
    if type(expected) is float and expected == 0.0:
        return copysign(1.0, expected) == copysign(1.0, observed)
    return True


def _compare_component(
    checkpoint: Checkpoint, expected: Atom, observed: object, component: int | None = None,
) -> Divergence | None:
    allowance = checkpoint.tolerance
    if allowance is None:
        if type(expected) is not type(observed):
            return Divergence(checkpoint.name, "type", expected, observed, component)
        if not _exact_equal(expected, observed):
            return Divergence(checkpoint.name, "exact", expected, observed, component)
        return None
    if type(observed) not in (int, float, Fraction):
        return Divergence(checkpoint.name, "type", expected, observed, component)
    if not _finite_number(observed):
        return Divergence(checkpoint.name, "nonfinite", expected, observed, component)
    reference = Fraction(expected)
    error = abs(Fraction(observed) - reference)
    limit = allowance.absolute + allowance.relative * abs(reference)
    if error > limit:
        return Divergence(checkpoint.name, "tolerance", expected, observed, component, error, limit)
    return None


def _compare(checkpoint: Checkpoint, observed: object) -> Divergence | None:
    expected = checkpoint.expected
    if type(expected) is MeasurementState or type(observed) is MeasurementState:
        if expected != observed:
            return Divergence(checkpoint.name, "state", expected, observed)
        return None
    if type(expected) is tuple:
        if type(observed) is not tuple or len(expected) != len(observed):
            return Divergence(checkpoint.name, "shape", expected, observed)
        for i, (reference, measured) in enumerate(zip(expected, observed)):
            divergence = _compare_component(checkpoint, reference, measured, i)
            if divergence is not None:
                return divergence
        return None
    if type(observed) is tuple:
        return Divergence(checkpoint.name, "shape", expected, observed)
    return _compare_component(checkpoint, expected, observed)


def compare_checkpoints(
    checkpoints: tuple[Checkpoint, ...], observations: Mapping[str, object],
) -> ValidationResult:
    """Stop at the first mismatch or unexecuted checkpoint in the declared order."""
    if (type(checkpoints) is not tuple or not 1 <= len(checkpoints) <= MAX_CHECKPOINTS
            or any(type(checkpoint) is not Checkpoint for checkpoint in checkpoints)):
        raise ValueError(f"declare 1 to {MAX_CHECKPOINTS} ordered checkpoints")
    if len({checkpoint.name for checkpoint in checkpoints}) != len(checkpoints):
        raise ValueError("checkpoint names must be unique")
    if not isinstance(observations, Mapping):
        raise ValueError("provide observations keyed by checkpoint name")

    matched = []
    for checkpoint in checkpoints:
        name = checkpoint.name
        if name not in observations:
            return ValidationResult("not_run", tuple(matched), Divergence(name, "missing", checkpoint.expected, None))
        observed = observations[name]
        if type(observed) is MeasurementState and observed.status == "not_run":
            return ValidationResult("not_run", tuple(matched), Divergence(name, "not_run", checkpoint.expected, observed))
        divergence = _compare(checkpoint, observed)
        if divergence is not None:
            return ValidationResult("failed", tuple(matched), divergence)
        matched.append(name)
    return ValidationResult("passed", tuple(matched))
