"""Map audio measurements to palette positions and check encoded sRGB pairs."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Context, Decimal, ROUND_HALF_EVEN, localcontext
from fractions import Fraction
from operator import gt, lt
from typing import Literal

from reference_validation import Real, _finite_number, _label


PositionStatus = Literal["in_range", "below_range", "above_range", "unavailable", "zero_power"]
Direction = Literal[1, -1]
RangeMode = Literal["fixed", "adaptive"]
_SRGB_BREAK = Fraction("0.04045")
_SRGB_WEIGHTS = (Decimal("0.2126"), Decimal("0.7152"), Decimal("0.0722"))
_SRGB_CONTEXT = Context(prec=48, rounding=ROUND_HALF_EVEN)
_CONTRAST_OFFSET = Decimal("0.05")


def _as_fraction(value: Real, field: str) -> Fraction:
    if not _finite_number(value):
        raise ValueError(f"{field} must be a finite real number")
    return Fraction(value)


@dataclass(frozen=True)
class ScaleCoordinate:
    """Keep the supplied finite value and its display state with the coordinate."""

    value: Real | None
    position: Fraction | None
    status: PositionStatus


@dataclass(frozen=True)
class OrderedScale:
    """A declared sequential range or a range with two sides about a center."""

    lower: Real
    upper: Real
    unit: str
    reference: str
    center: Real | None = None
    range_mode: RangeMode = "fixed"
    logarithmic_power: bool = False

    def __post_init__(self) -> None:
        lower = _as_fraction(self.lower, "lower bound")
        upper = _as_fraction(self.upper, "upper bound")
        if lower >= upper:
            raise ValueError("use an increasing range")
        if not _label(self.unit) or not _label(self.reference):
            raise ValueError("give the measurement unit and reference")
        if self.range_mode not in ("fixed", "adaptive") or type(self.logarithmic_power) is not bool:
            raise ValueError("declare the range mode and whether the input is a logarithmic power level")
        if self.center is not None:
            center = _as_fraction(self.center, "center")
            if not lower < center < upper:
                raise ValueError("put the center inside the range")
            object.__setattr__(self, "center", center)
        object.__setattr__(self, "lower", lower)
        object.__setattr__(self, "upper", upper)

    def map(self, value: Real | None) -> ScaleCoordinate:
        if value is None:
            return ScaleCoordinate(None, None, "unavailable")
        x = _as_fraction(value, "level")
        if x < self.lower:
            return ScaleCoordinate(value, Fraction(0), "below_range")
        if x > self.upper:
            return ScaleCoordinate(value, Fraction(1), "above_range")

        if self.center is None:
            position = (x - self.lower) / (self.upper - self.lower)
        elif x <= self.center:
            position = (x - self.lower) / (2 * (self.center - self.lower))
        else:
            position = (1 + (x - self.center) / (self.upper - self.center)) / 2
        return ScaleCoordinate(value, position, "in_range")

    def map_zero_power(self) -> ScaleCoordinate:
        """Map a confirmed linear zero to the declared logarithmic floor."""
        if not self.logarithmic_power:
            raise ValueError("declare a logarithmic power scale for this floor state")
        return ScaleCoordinate(None, Fraction(0), "zero_power")


@dataclass(frozen=True)
class PhaseScale:
    """An angle scale with the origin at the palette seam."""

    origin: Real
    period: Real
    unit: str
    direction: Direction = 1

    def __post_init__(self) -> None:
        origin = _as_fraction(self.origin, "origin")
        period = _as_fraction(self.period, "period")
        if period <= 0 or not _label(self.unit):
            raise ValueError("give a positive period and an angle unit")
        if type(self.direction) is not int or self.direction not in (1, -1):
            raise ValueError("use direction 1 or -1")
        object.__setattr__(self, "origin", origin)
        object.__setattr__(self, "period", period)

    def map(self, value: Real | None) -> ScaleCoordinate:
        if value is None:
            return ScaleCoordinate(None, None, "unavailable")
        offset = self.direction * (_as_fraction(value, "phase") - self.origin)
        return ScaleCoordinate(value, (offset % self.period) / self.period, "in_range")


@dataclass(frozen=True)
class SrgbColor:
    """Three encoded channels of an effective opaque sRGB color."""

    channels: tuple[Real, Real, Real]

    def __post_init__(self) -> None:
        if type(self.channels) is not tuple or len(self.channels) != 3:
            raise ValueError("give three encoded sRGB channels")
        channels = tuple(_as_fraction(c, "sRGB channel") for c in self.channels)
        if any(c < 0 or c > 1 for c in channels):
            raise ValueError("encoded sRGB channels must lie in [0, 1]")
        object.__setattr__(self, "channels", channels)

    @classmethod
    def from_rgb8(cls, red: int, green: int, blue: int) -> SrgbColor:
        channels = (red, green, blue)
        if any(type(c) is not int or not 0 <= c <= 255 for c in channels):
            raise ValueError("RGB8 channels must be integers in [0, 255]")
        return cls(tuple(Fraction(c, 255) for c in channels))


def _linear_channel(encoded: Fraction) -> Decimal:
    c = Decimal(encoded.numerator) / Decimal(encoded.denominator)
    if encoded <= _SRGB_BREAK:
        return c / Decimal("12.92")
    return ((c + Decimal("0.055")) / Decimal("1.055")) ** Decimal("2.4")


def relative_luminance(color: SrgbColor) -> Decimal:
    if type(color) is not SrgbColor:
        raise ValueError("supply an effective opaque sRGB color")
    with localcontext(_SRGB_CONTEXT):
        return sum(weight * _linear_channel(c) for weight, c in zip(_SRGB_WEIGHTS, color.channels))


@dataclass(frozen=True)
class ContrastCheck:
    ratio: Decimal
    minimum: Fraction

    @property
    def passed(self) -> bool:
        return Fraction(self.ratio) >= self.minimum


def check_contrast(foreground: SrgbColor, background: SrgbColor, minimum: Real) -> ContrastCheck:
    """Compare the computed ratio with the criterion selected by the caller."""
    threshold = _as_fraction(minimum, "minimum contrast")
    if threshold < 1:
        raise ValueError("minimum contrast must be at least 1")
    low, high = sorted((relative_luminance(foreground), relative_luminance(background)))
    with localcontext(_SRGB_CONTEXT):
        ratio = (high + _CONTRAST_OFFSET) / (low + _CONTRAST_OFFSET)
    return ContrastCheck(ratio, threshold)


def luminance_reversals(
    colors: tuple[SrgbColor, ...], *, direction: Direction = 1,
) -> tuple[tuple[int, int], ...]:
    """Find adjacent pairs that oppose the intended luminance ordering."""
    if type(colors) is not tuple or len(colors) < 2:
        raise ValueError("supply at least two ordered sRGB samples")
    if type(direction) is not int or direction not in (1, -1):
        raise ValueError("use direction 1 or -1")
    luminances = tuple(map(relative_luminance, colors))
    reverses = lt if direction == 1 else gt
    return tuple(
        (index, index + 1)
        for index, (left, right) in enumerate(zip(luminances, luminances[1:]))
        if reverses(right, left)
    )
