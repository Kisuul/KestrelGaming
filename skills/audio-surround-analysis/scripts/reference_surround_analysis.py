"""Measure a declared surround route and compare an aligned output observation."""

from __future__ import annotations

from dataclasses import dataclass, replace
from fractions import Fraction
from math import isfinite
from typing import Literal

from reference_channel_mapping import ChannelLayout, ChannelMatrix, apply_channel_matrix
from reference_oscilloscope import CaptureWindow, _is_label


Interval = tuple[int, int]
Plane = tuple[Fraction, ...]
Scalar = int | float | Fraction


@dataclass(frozen=True)
class LabeledCapture:
    layout: ChannelLayout
    window: CaptureWindow

    def __post_init__(self) -> None:
        if not isinstance(self.layout, ChannelLayout) or type(self.window) is not CaptureWindow:
            raise ValueError("provide a channel layout and a complete clocked capture")
        if self.layout.labels != self.window.epoch.channel_ids:
            raise ValueError("the layout must match the capture's ordered channels")

    @property
    def interval(self) -> Interval:
        return self.window.start_sample, self.window.end_sample_exclusive


@dataclass(frozen=True)
class SurroundRoute:
    matrix: ChannelMatrix
    source_tap: str
    output_tap: str
    peak_ceiling: Scalar = 1

    def __post_init__(self) -> None:
        if not isinstance(self.matrix, ChannelMatrix):
            raise ValueError("a surround route requires a declared channel matrix")
        if not _is_label(self.source_tap) or not _is_label(self.output_tap):
            raise ValueError("identify the source and output taps")
        value = self.peak_ceiling
        if (type(value) not in (int, float, Fraction)
                or (type(value) is float and not isfinite(value)) or value <= 0):
            raise ValueError("the sample-peak ceiling must be finite and positive")
        object.__setattr__(self, "peak_ceiling", Fraction(value))


@dataclass(frozen=True)
class ChannelLevels:
    label: str
    interval: Interval
    signed_peak: Fraction
    peak_sample: int
    mean: Fraction
    mean_square: Fraction

    @property
    def sample_peak(self) -> Fraction:
        return abs(self.signed_peak)


@dataclass(frozen=True)
class OutputLevels:
    levels: ChannelLevels
    ceiling: Fraction
    over_ceiling_samples: int

    @property
    def sample_headroom(self) -> Fraction:
        return self.ceiling - self.levels.sample_peak


@dataclass(frozen=True)
class RoutePrediction:
    rendered: OutputLevels
    unit_input_peak_bound: Fraction
    observed_input_peak_bound: Fraction
    analytic_mean_square: Fraction

    @property
    def rendered_minus_analytic_mean_square(self) -> Fraction:
        return self.rendered.levels.mean_square - self.analytic_mean_square


@dataclass(frozen=True)
class ChannelComparison:
    predicted: OutputLevels
    observed: OutputLevels
    residual_samples: Plane
    residual_levels: ChannelLevels


@dataclass(frozen=True)
class RenderComparison:
    observation: LabeledCapture | None
    interval: Interval | None
    channels: tuple[ChannelComparison, ...] = ()

    @property
    def status(self) -> Literal["unobserved", "no_overlap", "compared"]:
        if self.observation is None:
            return "unobserved"
        return "no_overlap" if self.interval is None else "compared"


@dataclass(frozen=True)
class SurroundAnalysis:
    route: SurroundRoute
    source: LabeledCapture
    predicted: LabeledCapture
    source_levels: tuple[ChannelLevels, ...]
    source_second_moments: tuple[tuple[Fraction, ...], ...]
    predictions: tuple[RoutePrediction, ...]
    comparison: RenderComparison

    @property
    def dropped_source_labels(self) -> tuple[str, ...]:
        return self.route.matrix.dropped_source_labels

    @property
    def silent_target_labels(self) -> tuple[str, ...]:
        return self.route.matrix.silent_target_labels


def _levels(plane: Plane, label: str, start: int) -> ChannelLevels:
    peak_index = max(range(len(plane)), key=lambda index: abs(plane[index]))
    frames = len(plane)
    return ChannelLevels(label, (start, start + frames), plane[peak_index], start + peak_index,
                         sum(plane) / frames, sum(sample**2 for sample in plane) / frames)


def _output_levels(plane: Plane, label: str, start: int, ceiling: Fraction) -> OutputLevels:
    return OutputLevels(_levels(plane, label, start), ceiling, sum(abs(sample) > ceiling for sample in plane))


def _planes(capture: LabeledCapture, start: int, end: int) -> tuple[Plane, ...]:
    first = start - capture.window.start_sample
    stop = end - capture.window.start_sample
    return tuple(tuple(map(Fraction, plane[first:stop])) for plane in capture.window.planes)


def _second_moments(planes: tuple[Plane, ...]) -> tuple[tuple[Fraction, ...], ...]:
    frames = len(planes[0])
    return tuple(tuple(sum(a * b for a, b in zip(x, y)) / frames for y in planes) for x in planes)


def _route_power(row: tuple[Fraction, ...], moments: tuple[tuple[Fraction, ...], ...]) -> Fraction:
    return sum(weight_j * sum(value * weight_k for value, weight_k in zip(moment_row, row))
               for weight_j, moment_row in zip(row, moments))


def _compare(
    prediction: LabeledCapture, observed: LabeledCapture | None, ceiling: Fraction,
) -> RenderComparison:
    if observed is None:
        return RenderComparison(None, None)
    if observed.layout != prediction.layout or observed.window.epoch != prediction.window.epoch:
        raise ValueError("observed output must match the ordered layout, output tap, clock, epoch, rate, and units")
    start = max(prediction.interval[0], observed.interval[0])
    end = min(prediction.interval[1], observed.interval[1])
    if start >= end:
        return RenderComparison(observed, None)

    channels = []
    for label, expected, measured in zip(prediction.layout.labels, _planes(prediction, start, end),
                                         _planes(observed, start, end)):
        residual = tuple(observed_sample - predicted_sample
                         for predicted_sample, observed_sample in zip(expected, measured))
        channels.append(ChannelComparison(_output_levels(expected, label, start, ceiling),
                                          _output_levels(measured, label, start, ceiling),
                                          residual, _levels(residual, label, start)))
    return RenderComparison(observed, (start, end), tuple(channels))


def analyze_surround(
    source: LabeledCapture, route: SurroundRoute, *, observed: LabeledCapture | None = None,
) -> SurroundAnalysis:
    """Compare declared matrix bounds and power with rendered PCM on one clock."""
    if type(source) is not LabeledCapture or type(route) is not SurroundRoute:
        raise ValueError("surround analysis requires a labeled source capture and route")
    if observed is not None and type(observed) is not LabeledCapture:
        raise ValueError("an observed output requires a labeled capture")
    if source.layout != route.matrix.source or source.window.epoch.tap_id != route.source_tap:
        raise ValueError("the ordered source layout and tap must match the declared route")
    start, end = source.interval
    epoch = source.window.epoch
    mapped = apply_channel_matrix(source.window.planes, route.matrix,
                                  epoch_id=epoch.epoch_id, start_sample=start)
    output_epoch = replace(epoch, tap_id=route.output_tap, channel_ids=route.matrix.target.labels)
    predicted = LabeledCapture(route.matrix.target, CaptureWindow(output_epoch, start, mapped["planar_samples"]))
    comparison = _compare(predicted, observed, route.peak_ceiling)

    inputs = _planes(source, start, end)
    moments = _second_moments(inputs)
    levels = tuple(_levels(plane, label, start) for label, plane in zip(source.layout.labels, inputs))
    predictions = []
    for label, plane, row, peak_bound in zip(predicted.layout.labels, _planes(predicted, start, end),
                                             route.matrix.coefficients, route.matrix.coherent_gain_bounds):
        observed_bound = sum(abs(coefficient) * channel.sample_peak for coefficient, channel in zip(row, levels))
        predictions.append(RoutePrediction(_output_levels(plane, label, start, route.peak_ceiling),
                                           peak_bound, observed_bound, _route_power(row, moments)))
    return SurroundAnalysis(route, source, predicted, levels, moments, tuple(predictions), comparison)
