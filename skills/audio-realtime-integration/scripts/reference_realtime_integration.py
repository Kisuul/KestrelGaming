"""Replay supplied callback timings and bounded analysis record delivery."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from reference_dropout_detection import FrameInterval
from reference_oscilloscope import ScopeEpoch
from reference_validation import Real, _finite_number, _label


Validity = Literal["observed", "synthetic", "unknown"]


@dataclass(frozen=True)
class CallbackTiming:
    """One invocation with timing coordinates on the same named clock."""

    frames: int
    rate_hz: Real
    clock_domain: str
    start_seconds: Real
    finish_seconds: Real
    deadline_seconds: Real | None = None
    release_seconds: Real | None = None

    def __post_init__(self) -> None:
        if type(self.frames) is not int or self.frames <= 0:
            raise ValueError("give a positive callback frame count")
        if not _label(self.clock_domain):
            raise ValueError("identify the timing clock")

        required = ("rate_hz", "start_seconds", "finish_seconds")
        optional = ("deadline_seconds", "release_seconds")
        for field in required + optional:
            value = getattr(self, field)
            if field in optional and value is None:
                continue
            if not _finite_number(value):
                raise ValueError(f"{field} must be finite")
            object.__setattr__(self, field, Fraction(value))

        if self.rate_hz <= 0:
            raise ValueError("give a positive stream rate")
        if self.finish_seconds < self.start_seconds:
            raise ValueError("finish precedes callback start")
        if self.release_seconds is not None and self.start_seconds < self.release_seconds:
            raise ValueError("start precedes callback release")

    @property
    def nominal_seconds(self) -> Fraction:
        return self.frames / self.rate_hz

    @property
    def duration_seconds(self) -> Fraction:
        return self.finish_seconds - self.start_seconds

    @property
    def start_delay_seconds(self) -> Fraction | None:
        if self.release_seconds is None:
            return None
        return self.start_seconds - self.release_seconds

    @property
    def margin_seconds(self) -> Fraction | None:
        if self.deadline_seconds is None:
            return None
        return self.deadline_seconds - self.finish_seconds

    @property
    def missed_deadline(self) -> bool | None:
        margin = self.margin_seconds
        return None if margin is None else margin < 0


@dataclass(frozen=True)
class AnalysisRecord:
    """An offered block descriptor for the optional analysis path."""

    epoch: ScopeEpoch
    support: FrameInterval
    validity: Validity = "observed"

    def __post_init__(self) -> None:
        if type(self.epoch) is not ScopeEpoch or type(self.support) is not FrameInterval:
            raise ValueError("give the source epoch and frame interval")
        if self.support.start_sample < self.epoch.origin_sample:
            raise ValueError("record begins before the epoch origin")
        if self.validity not in ("observed", "synthetic", "unknown"):
            raise ValueError("declare the record validity")


@dataclass(frozen=True)
class TerminalWatermark:
    epoch: ScopeEpoch
    end_sample_exclusive: int
    dropped_records: int
    dropped_frames: int

    @property
    def observed_frames(self) -> int:
        return self.end_sample_exclusive - self.epoch.origin_sample


@dataclass(frozen=True)
class DeliveryCoverage:
    terminal: TerminalWatermark
    delivered_frames: int
    gaps: tuple[FrameInterval, ...]

    @property
    def fraction(self) -> Fraction | None:
        observed = self.terminal.observed_frames
        return Fraction(self.delivered_frames, observed) if observed else None


class AnalysisHandoff:
    """One epoch of scripted offers, claims, releases, and terminal accounting."""

    def __init__(self, epoch: ScopeEpoch, *, capacity_records: int, max_block_frames: int) -> None:
        if type(epoch) is not ScopeEpoch:
            raise ValueError("give the source epoch")
        for name, value in (("record capacity", capacity_records), ("block limit", max_block_frames)):
            if type(value) is not int or value <= 0:
                raise ValueError(f"{name} must be a positive integer")

        self._epoch = epoch
        self._capacity = capacity_records
        self._max_block_frames = max_block_frames
        self._pending: deque[AnalysisRecord] = deque()
        self._claimed: AnalysisRecord | None = None
        self._observed_end = epoch.origin_sample
        self._dropped_records = 0
        self._dropped_frames = 0
        self._delivered_end = epoch.origin_sample
        self._delivered_frames = 0
        self._gaps: list[FrameInterval] = []
        self._terminal: TerminalWatermark | None = None

    @property
    def occupied_records(self) -> int:
        return len(self._pending)

    @property
    def observed_end(self) -> int:
        return self._observed_end

    def offer(self, record: AnalysisRecord) -> bool:
        """Publish a complete descriptor or count a full-queue drop."""
        if self._terminal is not None:
            raise ValueError("the producer has stopped")
        if type(record) is not AnalysisRecord or record.epoch != self._epoch:
            raise ValueError("give a record from the current epoch")
        span = record.support
        if span.start_sample != self._observed_end:
            raise ValueError("offer the next contiguous source interval")
        if span.frames > self._max_block_frames:
            raise ValueError("record exceeds the supported block limit")

        self._observed_end = span.end_sample_exclusive
        if self.occupied_records == self._capacity:
            self._dropped_records += 1
            self._dropped_frames += span.frames
            return False

        self._pending.append(record)
        return True

    def claim(self) -> AnalysisRecord | None:
        """Begin a read and keep the slot occupied."""
        if self._claimed is not None:
            raise ValueError("release the claimed record before another read")
        if self._pending:
            self._claimed = self._pending[0]
        return self._claimed

    def release(self, record: AnalysisRecord) -> None:
        """Complete the read and reclaim its slot."""
        if self._claimed is None or record is not self._claimed:
            raise ValueError("release the current claim")
        span = record.support
        if span.start_sample > self._delivered_end:
            self._gaps.append(FrameInterval(self._delivered_end, span.start_sample))
        self._delivered_end = span.end_sample_exclusive
        self._delivered_frames += span.frames
        self._pending.popleft()
        self._claimed = None

    def stop(self) -> TerminalWatermark:
        """Close the producer and expose its final counters outside the queue."""
        if self._terminal is None:
            self._terminal = TerminalWatermark(
                self._epoch, self._observed_end, self._dropped_records, self._dropped_frames,
            )
        return self._terminal

    def finish(self) -> DeliveryCoverage:
        """Summarize delivery after producer stop and complete reader drain."""
        if self._terminal is None or self._pending:
            raise ValueError("stop the producer and drain all records before finalizing")

        gaps = tuple(self._gaps)
        end = self._terminal.end_sample_exclusive
        if self._delivered_end < end:
            gaps += (FrameInterval(self._delivered_end, end),)
        return DeliveryCoverage(self._terminal, self._delivered_frames, gaps)
