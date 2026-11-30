"""Compare labeled stems or assign anonymous streams on a fixed sample support."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import chain, permutations
from math import inf, isfinite
from typing import Literal

from reference_codec_artifacts import _finite_rational, _mean_square, _power_db
from reference_dropout_detection import FrameInterval
from reference_oscilloscope import CaptureWindow, MAX_SAMPLE_INDEX, ScopeEpoch, _check_integer, _is_label


MAX_STEMS = 6
MAX_DIAGNOSTIC_WINDOWS = 16
Scalar = int | float | Fraction
Samples = tuple[Fraction, ...]
Assignment = tuple[tuple[str, str], ...]
StreamState = Literal["active", "observed_zero", "dc_only", "incomplete_support"]
ScoreState = Literal[
    "finite", "positive_infinity", "negative_infinity", "zero_reference",
    "zero_estimate", "incomplete_support",
]
ReferenceSumState = Literal["qualified", "mismatch", "incomplete_support"]


@dataclass(frozen=True)
class StemCapture:
    source_id: str
    capture: CaptureWindow
    offset_samples: int = 0

    def __post_init__(self) -> None:
        if not _is_label(self.source_id) or type(self.capture) is not CaptureWindow:
            raise ValueError("provide a source ID and a complete capture window")
        _check_integer(self.offset_samples, "signed sample offset", -MAX_SAMPLE_INDEX, MAX_SAMPLE_INDEX)


@dataclass(frozen=True)
class SeparationProfile:
    mode: Literal["named", "anonymous"]
    reference_sum_tolerance: Scalar | None
    remove_mean: bool = False

    def __post_init__(self) -> None:
        if self.mode not in ("named", "anonymous") or type(self.remove_mean) is not bool:
            raise ValueError("declare a source mode and a Boolean mean-removal policy")
        if self.reference_sum_tolerance is not None:
            tolerance = _finite_rational(self.reference_sum_tolerance, "reference sum MSE tolerance")
            if tolerance < 0:
                raise ValueError("reference sum MSE tolerance must be nonnegative")
            object.__setattr__(self, "reference_sum_tolerance", tolerance)


@dataclass(frozen=True)
class StreamEvidence:
    source_id: str
    epoch: ScopeEpoch
    offset_samples: int
    observed_support: FrameInterval | None
    status: StreamState
    raw_energy: Fraction | None = None
    effective_energy: Fraction | None = None


@dataclass(frozen=True)
class Projection:
    status: ScoreState
    si_sdr_db: float | None = None
    signed_gain: Fraction | None = None
    projected_energy: Fraction | None = None
    residual_energy: Fraction | None = None
    raw_mse: Fraction | None = None
    inactive_leakage_mse: Fraction | None = None


@dataclass(frozen=True)
class SourceScore:
    reference_id: str
    estimate_id: str | None
    estimate: Projection | None
    mixture_baseline: Projection

    @property
    def improvement_db(self) -> float | None:
        if self.estimate is None:
            return None
        separated = self.estimate.si_sdr_db
        baseline = self.mixture_baseline.si_sdr_db
        if separated is None or baseline is None or not (isfinite(separated) and isfinite(baseline)):
            return None
        return separated - baseline


@dataclass(frozen=True)
class Reconstruction:
    reference_status: ReferenceSumState
    reference_mse: Fraction | None
    estimate_mse: Fraction | None


@dataclass(frozen=True)
class IntervalReport:
    support: FrameInterval
    mixture: StreamEvidence
    references: tuple[StreamEvidence, ...]
    estimates: tuple[StreamEvidence, ...]
    reconstruction: Reconstruction | None
    scores: tuple[SourceScore, ...]


@dataclass(frozen=True)
class SeparationReport:
    profile: SeparationProfile
    assignment: Assignment
    assignment_score: Fraction | None
    assignment_ambiguous: bool
    unpaired_references: tuple[str, ...]
    unpaired_estimates: tuple[str, ...]
    whole: IntervalReport
    diagnostics: tuple[IntervalReport, ...]


@dataclass(frozen=True)
class _AlignedStream:
    evidence: StreamEvidence
    raw: Samples = ()
    effective: Samples = ()


def _dot(first: Samples, second: Samples) -> Fraction:
    return sum((a * b for a, b in zip(first, second)), Fraction(0))


def _center(plane: Samples) -> Samples:
    mean = sum(plane) / len(plane)
    return tuple(sample - mean for sample in plane)


def _align(stem: StemCapture, support: FrameInterval, remove_mean: bool) -> _AlignedStream:
    capture = stem.capture
    offset = stem.offset_samples
    start = max(support.start_sample, capture.start_sample - offset)
    end = min(support.end_sample_exclusive, capture.end_sample_exclusive - offset)
    observed = FrameInterval(start, end) if start < end else None
    metadata = stem.source_id, capture.epoch, offset, observed
    if observed != support:
        return _AlignedStream(StreamEvidence(*metadata, "incomplete_support"))

    left = start + offset - capture.start_sample
    right = left + support.frames
    planes = tuple(tuple(map(Fraction, plane[left:right])) for plane in capture.planes)
    raw = tuple(chain.from_iterable(planes))
    raw_energy = _dot(raw, raw)
    effective = tuple(chain.from_iterable(map(_center, planes))) if remove_mean else raw
    effective_energy = _dot(effective, effective) if remove_mean else raw_energy
    if effective_energy:
        status = "active"
    elif raw_energy:
        status = "dc_only"
    else:
        status = "observed_zero"
    return _AlignedStream(StreamEvidence(*metadata, status, raw_energy, effective_energy), raw, effective)


def _projection(reference: _AlignedStream, estimate: _AlignedStream) -> Projection:
    ref_energy = reference.evidence.effective_energy
    est_energy = estimate.evidence.effective_energy
    if ref_energy is None or est_energy is None:
        return Projection("incomplete_support")

    raw_mse = _mean_square(tuple(est - ref for ref, est in zip(reference.raw, estimate.raw)))
    if ref_energy == 0:
        leakage = raw_mse if reference.evidence.status == "observed_zero" else None
        return Projection("zero_reference", raw_mse=raw_mse, inactive_leakage_mse=leakage)

    cross = _dot(reference.effective, estimate.effective)
    gain = cross / ref_energy
    projected = gain * cross
    residual = est_energy - projected
    if est_energy == 0:
        status, db = "zero_estimate", None
    elif residual == 0:
        status, db = "positive_infinity", inf
    elif projected == 0:
        status, db = "negative_infinity", -inf
    else:
        status, db = "finite", _power_db(projected / residual)
    return Projection(status, db, gain, projected, residual, raw_mse)


def _sum_error(mixture: _AlignedStream, stems: tuple[_AlignedStream, ...]) -> Fraction | None:
    if any(stem.evidence.status == "incomplete_support" for stem in stems):
        return None
    residual = tuple(
        sample - sum(stem.raw[index] for stem in stems)
        for index, sample in enumerate(mixture.raw)
    )
    return _mean_square(residual)


def _reconstruction(
    mixture: _AlignedStream,
    references: tuple[_AlignedStream, ...],
    estimates: tuple[_AlignedStream, ...],
    tolerance: Fraction,
) -> Reconstruction:
    reference_mse = _sum_error(mixture, references)
    if reference_mse is None:
        status = "incomplete_support"
    elif reference_mse > tolerance:
        status = "mismatch"
    else:
        status = "qualified"
    return Reconstruction(status, reference_mse, _sum_error(mixture, estimates))


def _anonymous_assignment(
    references: tuple[_AlignedStream, ...], estimates: tuple[_AlignedStream, ...],
) -> tuple[Assignment, Fraction, bool]:
    active_refs = tuple(ref for ref in references if ref.evidence.status == "active")
    active_ests = tuple(est for est in estimates if est.evidence.status == "active")
    weights = {}
    for ref in active_refs:
        for est in active_ests:
            cross = _dot(ref.effective, est.effective)
            pair = ref.evidence.source_id, est.evidence.source_id
            weights[pair] = cross**2 / (ref.evidence.effective_energy * est.evidence.effective_energy)

    ref_ids = tuple(ref.evidence.source_id for ref in active_refs)
    est_ids = tuple(est.evidence.source_id for est in active_ests)
    if len(ref_ids) <= len(est_ids):
        candidates = (tuple(zip(ref_ids, order)) for order in permutations(est_ids, len(ref_ids)))
    else:
        candidates = (tuple(sorted(zip(order, est_ids))) for order in permutations(ref_ids, len(est_ids)))

    best_pairs, best_score, ambiguous = (), Fraction(-1), False
    for pairs in candidates:
        score = sum((weights[pair] for pair in pairs), Fraction(0))
        if score > best_score:
            best_pairs, best_score, ambiguous = pairs, score, False
        elif score == best_score:
            best_pairs, ambiguous = min(best_pairs, pairs), True
    return best_pairs, best_score, ambiguous


@dataclass(frozen=True)
class _AlignedInterval:
    support: FrameInterval
    mixture: _AlignedStream
    references: tuple[_AlignedStream, ...]
    estimates: tuple[_AlignedStream, ...]
    reconstruction: Reconstruction | None

    @property
    def reference_qualified(self) -> bool:
        return self.reconstruction is None or self.reconstruction.reference_status == "qualified"

    def report(self, assignment: Assignment, *, score_sources: bool) -> IntervalReport:
        scores = []
        if score_sources:
            outputs = {est.evidence.source_id: est for est in self.estimates}
            matched_ids = dict(assignment)
            for ref in self.references:
                ref_id = ref.evidence.source_id
                est_id = matched_ids.get(ref_id)
                estimate = _projection(ref, outputs[est_id]) if est_id is not None else None
                scores.append(SourceScore(ref_id, est_id, estimate, _projection(ref, self.mixture)))
        return IntervalReport(
            self.support, self.mixture.evidence,
            tuple(ref.evidence for ref in self.references),
            tuple(est.evidence for est in self.estimates),
            self.reconstruction, tuple(scores),
        )


def _align_interval(
    mixture: StemCapture,
    references: tuple[StemCapture, ...],
    estimates: tuple[StemCapture, ...],
    support: FrameInterval,
    profile: SeparationProfile,
) -> _AlignedInterval:
    aligned_mix = _align(mixture, support, profile.remove_mean)
    refs = tuple(_align(stem, support, profile.remove_mean) for stem in references)
    ests = tuple(_align(stem, support, profile.remove_mean) for stem in estimates)
    tolerance = profile.reference_sum_tolerance
    reconstruction = _reconstruction(aligned_mix, refs, ests, tolerance) if tolerance is not None else None
    return _AlignedInterval(support, aligned_mix, refs, ests, reconstruction)


def _layout(epoch: ScopeEpoch) -> tuple[str, Fraction, str, tuple[str, ...]]:
    return epoch.clock_domain, epoch.rate_hz, epoch.units, epoch.channel_ids


def _stems(stems: tuple[StemCapture, ...], mix_epoch: ScopeEpoch) -> tuple[StemCapture, ...]:
    if type(stems) is not tuple or len(stems) > MAX_STEMS or any(type(stem) is not StemCapture for stem in stems):
        raise ValueError(f"provide a tuple of up to {MAX_STEMS} stem captures")
    if len({stem.source_id for stem in stems}) != len(stems):
        raise ValueError("stem IDs must be unique on each side")
    if any(_layout(stem.capture.epoch) != _layout(mix_epoch) for stem in stems):
        raise ValueError("stem and mixture require the same clock, rate, units, and ordered channels")
    return tuple(sorted(stems, key=lambda stem: stem.source_id))


def evaluate_separation(
    mixture: CaptureWindow,
    references: tuple[StemCapture, ...],
    estimates: tuple[StemCapture, ...],
    profile: SeparationProfile,
    *,
    diagnostic_windows: tuple[FrameInterval, ...] = (),
) -> SeparationReport:
    """Use the mixture interval as the unit and retain its mapping in diagnostics."""
    if type(mixture) is not CaptureWindow or type(profile) is not SeparationProfile:
        raise ValueError("provide the mixture capture and separation profile")
    support = FrameInterval(mixture.start_sample, mixture.end_sample_exclusive)
    refs = _stems(references, mixture.epoch)
    ests = _stems(estimates, mixture.epoch)
    if not refs:
        raise ValueError("provide at least one reference stem")
    if (type(diagnostic_windows) is not tuple or len(diagnostic_windows) > MAX_DIAGNOSTIC_WINDOWS
            or any(type(window) is not FrameInterval
                   or window.start_sample < support.start_sample
                   or window.end_sample_exclusive > support.end_sample_exclusive
                   for window in diagnostic_windows)):
        raise ValueError(f"provide up to {MAX_DIAGNOSTIC_WINDOWS} diagnostic intervals within the mixture")

    mixture_stem = StemCapture("mixture", mixture)
    whole = _align_interval(mixture_stem, refs, ests, support, profile)
    ref_ids = {stem.source_id for stem in refs}
    est_ids = {stem.source_id for stem in ests}
    assignment, assignment_score, ambiguous = (), None, False
    if profile.mode == "named":
        assignment = tuple((source_id, source_id) for source_id in sorted(ref_ids & est_ids))
    elif whole.reference_qualified:
        assignment, assignment_score, ambiguous = _anonymous_assignment(whole.references, whole.estimates)

    windows = (_align_interval(mixture_stem, refs, ests, window, profile) for window in diagnostic_windows)
    return SeparationReport(
        profile, assignment, assignment_score, ambiguous,
        tuple(sorted(ref_ids - {ref_id for ref_id, _ in assignment})),
        tuple(sorted(est_ids - {est_id for _, est_id in assignment})),
        whole.report(assignment, score_sources=whole.reference_qualified),
        tuple(window.report(assignment, score_sources=whole.reference_qualified) for window in windows),
    )
