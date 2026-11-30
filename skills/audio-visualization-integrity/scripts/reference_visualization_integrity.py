"""Bounded display projections that retain waveform and spectral support."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import chain, groupby
from typing import Literal, Union

from reference_codec_artifacts import _finite_rational, _power_db
from reference_dropout_detection import FrameInterval
from reference_oscilloscope import (
    ChannelExtrema, ScopeEpoch, ScopePoint, _check_integer, _extrema, _is_label,
)
from reference_perceptual_quality import CaptureTrack, MAX_TRACK_FRAMES


MAX_PSD_CELLS = 1024
Scalar = Union[int, float, Fraction]
CoverageStatus = Literal["complete", "partial", "unavailable"]


def _coverage_status(covered: Scalar, requested: Scalar) -> CoverageStatus:
    if covered == 0:
        return "unavailable"
    return "complete" if covered == requested else "partial"


@dataclass(frozen=True)
class WaveformRun:
    support: FrameInterval
    points_by_channel: tuple[tuple[ScopePoint, ...], ...]


@dataclass(frozen=True)
class WaveformBucket:
    support: FrameInterval
    extrema: tuple[ChannelExtrema, ...]
    pieces: tuple[WaveformRun, ...]

    @property
    def valid_count(self) -> int:
        return sum(piece.support.frames for piece in self.pieces)

    @property
    def status(self) -> CoverageStatus:
        return _coverage_status(self.valid_count, self.support.frames)


@dataclass(frozen=True)
class WaveformView:
    track: CaptureTrack
    viewport: FrameInterval
    width: int
    buckets: tuple[WaveformBucket, ...] = ()
    point_runs: tuple[WaveformRun, ...] = ()

    @property
    def mode(self) -> Literal["min_max", "points"]:
        return "points" if self.width > self.viewport.frames else "min_max"

    def bucket_at(self, sample_index: int) -> WaveformBucket | None:
        """Look up the aggregate that owns the requested sample coordinate."""
        _check_integer(sample_index, "sample coordinate", self.viewport.start_sample,
                       self.viewport.end_sample_exclusive - 1)
        if self.mode == "points":
            return None
        offset = sample_index - self.viewport.start_sample
        # Invert floor(j * length / width) <= offset using integer arithmetic.
        column = ((offset + 1) * self.width - 1) // self.viewport.frames
        return self.buckets[column]

    def sample_at(self, sample_index: int) -> ScopePoint | None:
        """Return the original sample vector at the coordinate, or a gap."""
        _check_integer(sample_index, "sample coordinate", self.viewport.start_sample,
                       self.viewport.end_sample_exclusive - 1)
        for window in self.track.windows:
            left = window.start_sample
            if left > sample_index:
                break
            if sample_index < window.end_sample_exclusive:
                offset = sample_index - left
                return ScopePoint(sample_index, tuple(plane[offset] for plane in window.planes))
        return None

    def line_runs(self) -> tuple[WaveformRun, ...]:
        """Join adjacent bucket pieces only when their observed support touches."""
        if self.mode == "points":
            return self.point_runs
        groups = []
        for piece in chain.from_iterable(bucket.pieces for bucket in self.buckets):
            if not groups or groups[-1][-1].support.end_sample_exclusive != piece.support.start_sample:
                groups.append([])
            groups[-1].append(piece)
        return tuple(
            WaveformRun(
                FrameInterval(group[0].support.start_sample, group[-1].support.end_sample_exclusive),
                tuple(tuple(chain.from_iterable(piece.points_by_channel[channel] for piece in group))
                      for channel in range(len(self.track.epoch.channel_ids))),
            )
            for group in groups
        )


def _observed_points(track: CaptureTrack, viewport: FrameInterval) -> dict[int, ScopePoint]:
    points = {}
    for window in track.windows:
        start = max(window.start_sample, viewport.start_sample)
        end = min(window.end_sample_exclusive, viewport.end_sample_exclusive)
        for index in range(start, end):
            offset = index - window.start_sample
            points[index] = ScopePoint(index, tuple(plane[offset] for plane in window.planes))
    return points


def _observed_extrema(points: tuple[ScopePoint, ...]) -> tuple[ChannelExtrema, ...]:
    extrema = []
    for plane in zip(*(point.values for point in points)):
        limits = _extrema(plane, 0, len(plane), 0)
        extrema.append(ChannelExtrema(
            limits.minimum, limits.maximum,
            points[limits.minimum_sample].sample_index, points[limits.maximum_sample].sample_index,
        ))
    return tuple(extrema)


def _piece_points(points: tuple[ScopePoint, ...], extrema: ChannelExtrema) -> tuple[ScopePoint, ...]:
    first, last = points[0].sample_index, points[-1].sample_index
    indices = {first, last, extrema.minimum_sample, extrema.maximum_sample}
    return tuple(points[index - first] for index in sorted(indices))


def _waveform_runs(points: tuple[ScopePoint, ...], *, reduced: bool) -> tuple[WaveformRun, ...]:
    runs = []
    for _, group in groupby(enumerate(points), key=lambda item: item[1].sample_index - item[0]):
        run = tuple(point for _, point in group)
        interval = FrameInterval(run[0].sample_index, run[-1].sample_index + 1)
        if reduced:
            by_channel = tuple(_piece_points(run, limits) for limits in _observed_extrema(run))
        else:
            by_channel = (run,) * len(run[0].values)
        runs.append(WaveformRun(interval, by_channel))
    return tuple(runs)


def project_waveform_view(track: CaptureTrack, viewport: FrameInterval, *, width: int) -> WaveformView:
    """Project an observed track on the oscilloscope's half-open bucket grid."""
    if type(track) is not CaptureTrack or type(viewport) is not FrameInterval:
        raise ValueError("provide a capture track and a viewport interval")
    if viewport.start_sample < track.epoch.origin_sample:
        raise ValueError("the viewport must lie within the source epoch")
    _check_integer(viewport.frames, "viewport length", 1, MAX_TRACK_FRAMES)
    if type(width) is not int or width < 1:
        raise ValueError("width must be a positive integer")

    points = _observed_points(track, viewport)
    if width > viewport.frames:
        runs = _waveform_runs(tuple(points.values()), reduced=False)
        return WaveformView(track, viewport, width, point_runs=runs)

    buckets = []
    left = viewport.start_sample
    for column in range(width):
        right = viewport.start_sample + (column + 1) * viewport.frames // width
        samples = tuple(points[index] for index in range(left, right) if index in points)
        buckets.append(WaveformBucket(
            FrameInterval(left, right), _observed_extrema(samples), _waveform_runs(samples, reduced=True),
        ))
        left = right
    return WaveformView(track, viewport, width, tuple(buckets))


@dataclass(frozen=True)
class FrequencySpan:
    lower_hz: Scalar
    upper_hz: Scalar

    def __post_init__(self) -> None:
        lower = _finite_rational(self.lower_hz, "lower frequency")
        upper = _finite_rational(self.upper_hz, "upper frequency")
        if not 0 <= lower < upper:
            raise ValueError("frequency edges must be nonnegative and increasing")
        object.__setattr__(self, "lower_hz", lower)
        object.__setattr__(self, "upper_hz", upper)

    @property
    def width_hz(self) -> Fraction:
        return self.upper_hz - self.lower_hz


@dataclass(frozen=True)
class DensityCell:
    span: FrequencySpan
    density: Scalar | None

    def __post_init__(self) -> None:
        if type(self.span) is not FrequencySpan:
            raise ValueError("provide a frequency span for the density cell")
        if self.density is not None:
            density = _finite_rational(self.density, "power density")
            if density < 0:
                raise ValueError("power density must be nonnegative")
            object.__setattr__(self, "density", density)


@dataclass(frozen=True)
class BandProjection:
    epoch: ScopeEpoch
    channel_id: str
    aperture: FrameInterval
    requested: FrequencySpan
    power_unit: str
    cells: tuple[DensityCell, ...]
    overlaps: tuple[tuple[int, FrequencySpan], ...]
    covered_power: Fraction | None

    @property
    def covered_width_hz(self) -> Fraction:
        return sum((span.width_hz for _, span in self.overlaps), Fraction(0))

    @property
    def status(self) -> CoverageStatus:
        return _coverage_status(self.covered_width_hz, self.requested.width_hz)

    @property
    def covered_mean_density(self) -> Fraction | None:
        if self.covered_power is None:
            return None
        return self.covered_power / self.covered_width_hz

    @property
    def density_unit(self) -> str:
        return f"{self.power_unit}/Hz"

    def level_db(
        self, reference: Scalar, *, reference_unit: str,
        statistic: Literal["covered_power", "covered_mean_density"],
    ) -> float | None:
        """Convert the named covered statistic relative to a same-unit reference."""
        if statistic == "covered_power":
            value, unit = self.covered_power, self.power_unit
        elif statistic == "covered_mean_density":
            value, unit = self.covered_mean_density, self.density_unit
        else:
            raise ValueError("select covered band power or covered mean density")
        reference = _finite_rational(reference, "power reference")
        if reference <= 0 or reference_unit != unit:
            raise ValueError("give a positive reference in the selected statistic's units")
        return None if value is None else _power_db(value / reference)


def project_density_band(
    cells: tuple[DensityCell, ...], band: FrequencySpan, *, epoch: ScopeEpoch,
    channel_id: str, aperture: FrameInterval, power_unit: str,
) -> BandProjection:
    """Integrate disjoint piecewise-constant, one-sided PSD cells in hertz."""
    if type(epoch) is not ScopeEpoch or not _is_label(channel_id) or channel_id not in epoch.channel_ids:
        raise ValueError("use an identified channel in the source epoch")
    if type(aperture) is not FrameInterval or aperture.start_sample < epoch.origin_sample:
        raise ValueError("give an analysis aperture in the source epoch")
    if type(band) is not FrequencySpan or not _is_label(power_unit):
        raise ValueError("give a requested frequency span and its power unit")
    if (type(cells) is not tuple or len(cells) > MAX_PSD_CELLS
            or any(type(cell) is not DensityCell for cell in cells)):
        raise ValueError(f"give a tuple of up to {MAX_PSD_CELLS} density cells")
    nyquist = epoch.rate_hz / 2
    if band.upper_hz > nyquist or any(cell.span.upper_hz > nyquist for cell in cells):
        raise ValueError("one-sided spans must lie from DC through Nyquist")
    if any(first.span.upper_hz > second.span.lower_hz for first, second in zip(cells, cells[1:])):
        raise ValueError("density cells must be ordered and disjoint")

    overlaps = []
    power = Fraction(0)
    for index, cell in enumerate(cells):
        if cell.density is None:
            continue
        lower = max(band.lower_hz, cell.span.lower_hz)
        upper = min(band.upper_hz, cell.span.upper_hz)
        if lower < upper:
            overlap = FrequencySpan(lower, upper)
            overlaps.append((index, overlap))
            power += cell.density * overlap.width_hz
    return BandProjection(
        epoch, channel_id, aperture, band, power_unit, cells, tuple(overlaps),
        power if overlaps else None,
    )
