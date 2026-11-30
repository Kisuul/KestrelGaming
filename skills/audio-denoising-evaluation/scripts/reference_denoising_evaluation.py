"""Bounded paired measurements for controlled noisy input and processed output."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import chain, groupby
from math import inf
from typing import Literal

from reference_codec_artifacts import _finite_rational, _mean_square, _power_db
from reference_dropout_detection import FrameInterval
from reference_oscilloscope import MAX_SAMPLE_INDEX, ScopeEpoch, _check_integer, _is_label
from reference_perceptual_quality import MAX_TRACK_FRAMES, CaptureTrack, _sample_index
from reference_source_separation import (
    MAX_DIAGNOSTIC_WINDOWS, Samples, SourceScore, StreamEvidence, _AlignedStream,
    _center, _dot, _layout, _projection,
)


Scalar = int | float | Fraction
IndexedFrames = dict[int, tuple[Fraction, ...]]
BasisState = Literal["joint", "target_only", "noise_only", "zero_basis", "dependent", "below_floor"]
WindowState = Literal["measured", "incomplete_support", "mixture_mismatch"]


@dataclass(frozen=True)
class TrackMap:
    track: CaptureTrack
    offset_samples: int
    alignment_id: str

    def __post_init__(self) -> None:
        if type(self.track) is not CaptureTrack or not _is_label(self.alignment_id):
            raise ValueError("supply a capture track and identify its alignment evidence")
        _check_integer(self.offset_samples, "signed sample offset", -MAX_SAMPLE_INDEX, MAX_SAMPLE_INDEX)


@dataclass(frozen=True)
class DenoisingProfile:
    mixture_mse_tolerance: Scalar
    minimum_normalized_determinant: Scalar
    remove_mean: bool = False

    def __post_init__(self) -> None:
        tolerance = _finite_rational(self.mixture_mse_tolerance, "mixture MSE tolerance")
        floor = _finite_rational(self.minimum_normalized_determinant, "normalized determinant floor")
        if tolerance < 0 or not 0 <= floor <= 1 or type(self.remove_mean) is not bool:
            raise ValueError("use a nonnegative tolerance, a floor in [0, 1], and a Boolean mean policy")
        object.__setattr__(self, "mixture_mse_tolerance", tolerance)
        object.__setattr__(self, "minimum_normalized_determinant", floor)


@dataclass(frozen=True)
class Coverage:
    input_frames: int
    target_frames: int
    noise_frames: int
    output_frames: int
    construction_frames: int
    paired_support: tuple[FrameInterval, ...]

    @property
    def paired_frames(self) -> int:
        return sum(interval.frames for interval in self.paired_support)


@dataclass(frozen=True)
class Basis:
    status: BasisState
    target_energy: Fraction
    noise_energy: Fraction
    cross: Fraction
    normalized_determinant: Fraction | None

    @property
    def reference_snr_db(self) -> float | None:
        if self.noise_energy:
            return _power_db(self.target_energy / self.noise_energy)
        return inf if self.target_energy else None


@dataclass(frozen=True)
class ComponentFit:
    target_coefficient: Fraction | None
    noise_coefficient: Fraction | None
    unexplained_mse: Fraction

    @property
    def target_gain_db(self) -> float | None:
        if self.target_coefficient is None:
            return None
        return _power_db(self.target_coefficient**2)


@dataclass(frozen=True)
class DenoisingMeasurement:
    basis: Basis
    target: SourceScore
    input_mean_square: Fraction
    output_mean_square: Fraction
    input_fit: ComponentFit | None
    output_fit: ComponentFit | None

    @property
    def coherent_noise_attenuation_db(self) -> float | None:
        if self.input_fit is None or self.output_fit is None:
            return None
        before = self.input_fit.noise_coefficient
        after = self.output_fit.noise_coefficient
        if not before or after is None:
            return None
        return _power_db((before / after)**2) if after else inf

    @property
    def inactive_target_attenuation_db(self) -> float | None:
        if self.basis.target_energy or not self.input_mean_square:
            return None
        return _power_db(self.input_mean_square / self.output_mean_square) if self.output_mean_square else inf


@dataclass(frozen=True)
class DenoisingWindow:
    interval: FrameInterval
    coverage: Coverage
    status: WindowState
    mixture_mse: Fraction | None
    measurement: DenoisingMeasurement | None = None


@dataclass(frozen=True)
class DenoisingReport:
    profile: DenoisingProfile
    input_epoch: ScopeEpoch
    target: TrackMap
    noise: TrackMap
    output: TrackMap
    processing_delay_samples: Fraction | None
    whole: DenoisingWindow
    diagnostics: tuple[DenoisingWindow, ...]


def _basis(target: Samples, noise: Samples, minimum: Scalar) -> Basis:
    s_energy = _dot(target, target)
    v_energy = _dot(noise, noise)
    cross = _dot(target, noise)
    normal = None
    if s_energy and v_energy:
        normal = 1 - cross**2 / (s_energy * v_energy)
        if normal == 0:
            status = "dependent"
        elif normal < minimum:
            status = "below_floor"
        else:
            status = "joint"
    elif s_energy:
        status = "target_only"
    elif v_energy:
        status = "noise_only"
    else:
        status = "zero_basis"
    return Basis(status, s_energy, v_energy, cross, normal)


def _fit(target: Samples, noise: Samples, signal: Samples, basis: Basis) -> ComponentFit | None:
    if basis.status in ("dependent", "below_floor"):
        return None
    s_energy, v_energy, cross = basis.target_energy, basis.noise_energy, basis.cross
    p, r = _dot(target, signal), _dot(noise, signal)
    if basis.status == "joint":
        determinant = s_energy * v_energy - cross**2
        a = (v_energy * p - cross * r) / determinant
        b = (s_energy * r - cross * p) / determinant
    else:
        a = p / s_energy if s_energy else None
        b = r / v_energy if v_energy else None
    residual = tuple(
        value - (a or 0) * s - (b or 0) * v for s, v, value in zip(target, noise, signal, strict=True)
    )
    return ComponentFit(a, b, _mean_square(residual))


def _paired_intervals(positions: set[int]) -> tuple[FrameInterval, ...]:
    spans = []
    for _, run in groupby(enumerate(sorted(positions)), key=lambda item: item[1] - item[0]):
        indices = [position for _, position in run]
        spans.append(FrameInterval(indices[0], indices[-1] + 1))
    return tuple(spans)


def _planes(frames: IndexedFrames, interval: FrameInterval) -> tuple[Samples, ...]:
    return tuple(zip(*(frames[i] for i in range(interval.start_sample, interval.end_sample_exclusive)), strict=True))


def _stream(
    planes: tuple[Samples, ...], support: FrameInterval, source_id: str, mapping: TrackMap,
    remove_mean: bool,
) -> _AlignedStream:
    raw = tuple(chain.from_iterable(planes))
    effective = tuple(chain.from_iterable(map(_center, planes))) if remove_mean else raw
    raw_energy = _dot(raw, raw)
    effective_energy = _dot(effective, effective) if remove_mean else raw_energy
    if effective_energy:
        state = "active"
    elif raw_energy:
        state = "dc_only"
    else:
        state = "observed_zero"
    evidence = StreamEvidence(
        source_id, mapping.track.epoch, mapping.offset_samples, support, state, raw_energy, effective_energy,
    )
    return _AlignedStream(evidence, raw, effective)


def _evaluate_window(
    interval: FrameInterval,
    mappings: tuple[TrackMap, TrackMap, TrackMap, TrackMap],
    frames: tuple[IndexedFrames, IndexedFrames, IndexedFrames, IndexedFrames],
    profile: DenoisingProfile,
) -> DenoisingWindow:
    positions = set(range(interval.start_sample, interval.end_sample_exclusive))
    input_pos, target_pos, noise_pos, output_pos = (positions.intersection(index) for index in frames)
    construction = input_pos & target_pos & noise_pos
    paired = construction & output_pos
    coverage = Coverage(
        len(input_pos), len(target_pos), len(noise_pos), len(output_pos),
        len(construction), _paired_intervals(paired),
    )
    if len(construction) < interval.frames:
        return DenoisingWindow(interval, coverage, "incomplete_support", None)

    input_planes, target_planes, noise_planes = (_planes(index, interval) for index in frames[:3])
    raw_input = tuple(chain.from_iterable(input_planes))
    raw_target = tuple(chain.from_iterable(target_planes))
    raw_noise = tuple(chain.from_iterable(noise_planes))
    mixture_mse = _mean_square(tuple(
        x - s - v for x, s, v in zip(raw_input, raw_target, raw_noise, strict=True)
    ))
    if mixture_mse > profile.mixture_mse_tolerance:
        return DenoisingWindow(interval, coverage, "mixture_mismatch", mixture_mse)
    if len(paired) < interval.frames:
        return DenoisingWindow(interval, coverage, "incomplete_support", mixture_mse)

    input_map, target_map, _, output_map = mappings
    baseline = _stream(input_planes, interval, "input", input_map, profile.remove_mean)
    target = _stream(target_planes, interval, "target", target_map, profile.remove_mean)
    output = _stream(_planes(frames[3], interval), interval, "output", output_map, profile.remove_mean)
    target_score = SourceScore("target", "output", _projection(target, output), _projection(target, baseline))
    basis = _basis(raw_target, raw_noise, profile.minimum_normalized_determinant)
    measurement = DenoisingMeasurement(
        basis, target_score, _mean_square(raw_input), _mean_square(output.raw),
        _fit(raw_target, raw_noise, raw_input, basis),
        _fit(raw_target, raw_noise, output.raw, basis),
    )
    return DenoisingWindow(interval, coverage, "measured", mixture_mse, measurement)


def evaluate_denoising(
    noisy_input: CaptureTrack,
    target: TrackMap,
    noise: TrackMap,
    output: TrackMap,
    profile: DenoisingProfile,
    *,
    interval: FrameInterval,
    diagnostic_windows: tuple[FrameInterval, ...] = (),
    processing_delay_samples: Scalar | None = None,
) -> DenoisingReport:
    """Evaluate each declared interval against its own input and reference support."""
    if type(noisy_input) is not CaptureTrack or type(profile) is not DenoisingProfile:
        raise ValueError("supply a noisy input track and a denoising profile")
    if any(type(mapping) is not TrackMap for mapping in (target, noise, output)):
        raise ValueError("supply a declared map for the target, noise, and output")
    epoch = noisy_input.epoch
    if type(interval) is not FrameInterval or interval.start_sample < epoch.origin_sample:
        raise ValueError("request an interval within the noisy input epoch")
    _check_integer(interval.frames, "requested interval length", 1, MAX_TRACK_FRAMES)
    if (type(diagnostic_windows) is not tuple or len(diagnostic_windows) > MAX_DIAGNOSTIC_WINDOWS
            or any(type(window) is not FrameInterval
                   or window.start_sample < interval.start_sample
                   or window.end_sample_exclusive > interval.end_sample_exclusive
                   for window in diagnostic_windows)):
        raise ValueError(f"supply up to {MAX_DIAGNOSTIC_WINDOWS} diagnostic intervals within the request")
    delay = None
    if processing_delay_samples is not None:
        delay = _finite_rational(processing_delay_samples, "measured processing delay")
        if delay < 0:
            raise ValueError("measured processing delay must be nonnegative")

    if any(_layout(mapping.track.epoch) != _layout(epoch) for mapping in (target, noise, output)):
        raise ValueError("use the same clock, rate, units, and ordered channels on every track")

    maps = TrackMap(noisy_input, 0, "input coordinates"), target, noise, output
    source_frames = tuple(_sample_index(mapping.track, epoch.channel_ids, mapping.offset_samples)
                          for mapping in maps)
    whole = _evaluate_window(interval, maps, source_frames, profile)
    diagnostics = tuple(_evaluate_window(window, maps, source_frames, profile) for window in diagnostic_windows)
    return DenoisingReport(profile, epoch, target, noise, output, delay, whole, diagnostics)
