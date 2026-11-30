"""Replay causal FIR support, offline checkpoints, and pooled RMS evidence."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from sys import float_info
from typing import Literal, Optional

from reference_dropout_detection import FrameInterval
from reference_oscilloscope import ScopeEpoch
from reference_stereo_correlation import _sqrt_binary64
from reference_validation import Real, _finite_number, _label


InputSample = Optional[Real]
ExactSample = Optional[Fraction]
TailMode = Literal["prefix", "full"]
_MAX_BINARY64_SQUARE = Fraction(float_info.max) ** 2


def _contained(span: object, outer: FrameInterval) -> bool:
    return (
        type(span) is FrameInterval
        and outer.start_sample <= span.start_sample
        and span.end_sample_exclusive <= outer.end_sample_exclusive
    )


def _samples(values: tuple[InputSample, ...]) -> tuple[ExactSample, ...]:
    if any(value is not None and not _finite_number(value) for value in values):
        raise ValueError("give finite samples or an explicit unavailable sample")
    return tuple(None if value is None else Fraction(value) for value in values)


@dataclass(frozen=True)
class DecodedRecord:
    input_id: str
    decoder_id: str
    epoch: ScopeEpoch
    channel_id: str
    support: FrameInterval

    def __post_init__(self) -> None:
        if not _label(self.input_id) or not _label(self.decoder_id):
            raise ValueError("identify the input and its decoder configuration")
        if type(self.epoch) is not ScopeEpoch or self.channel_id not in self.epoch.channel_ids:
            raise ValueError("give a channel in the source epoch")
        if type(self.support) is not FrameInterval or self.support.start_sample < self.epoch.origin_sample:
            raise ValueError("give a record interval in the source epoch")


@dataclass(frozen=True)
class FIRPlan:
    """The effective source is the whole record or a declared isolated interval."""

    record: DecodedRecord
    configuration_id: str
    taps: tuple[Real, ...]
    tail: TailMode = "prefix"
    isolated_input: FrameInterval | None = None
    output_selection: FrameInterval | None = None

    def __post_init__(self) -> None:
        if type(self.record) is not DecodedRecord or not _label(self.configuration_id):
            raise ValueError("identify the decoded record and analysis configuration")
        if type(self.taps) is not tuple or not self.taps or not all(map(_finite_number, self.taps)):
            raise ValueError("give a nonempty tuple of finite FIR taps")
        if self.tail not in ("prefix", "full"):
            raise ValueError("choose the causal prefix or full convolution")
        if self.isolated_input is not None and not _contained(self.isolated_input, self.record.support):
            raise ValueError("keep the isolated input within the decoded record")
        object.__setattr__(self, "taps", tuple(map(Fraction, self.taps)))
        natural = self.natural_output
        if self.output_selection is not None and not _contained(self.output_selection, natural):
            raise ValueError("keep the output selection within the declared filter output")

    @property
    def input_support(self) -> FrameInterval:
        return self.record.support if self.isolated_input is None else self.isolated_input

    @property
    def natural_output(self) -> FrameInterval:
        source = self.input_support
        extra = len(self.taps) - 1 if self.tail == "full" else 0
        return FrameInterval(source.start_sample, source.end_sample_exclusive + extra)

    @property
    def output_support(self) -> FrameInterval:
        return self.natural_output if self.output_selection is None else self.output_selection


@dataclass(frozen=True)
class FIRBlock:
    support: FrameInterval
    values: tuple[ExactSample, ...]
    edge_extended: tuple[bool, ...]


@dataclass(frozen=True)
class FIRCheckpoint:
    """A state to retain together with its committed output frontier."""

    plan: FIRPlan
    next_input: int
    next_output: int
    history: tuple[ExactSample, ...]
    finished: bool


class FIRRun:
    """Apply the plan to consecutive chunks, with zero extension at its edges."""

    def __init__(self, plan: FIRPlan, *, checkpoint: FIRCheckpoint | None = None) -> None:
        if type(plan) is not FIRPlan:
            raise ValueError("give the FIR plan")
        self._plan = plan
        self._input = plan.input_support
        self._output = plan.output_support
        self._finish_at = plan.natural_output.end_sample_exclusive
        self._history_width = len(plan.taps) - 1
        self._next_input = self._input.start_sample
        self._history: tuple[ExactSample, ...] = ()
        self._finished = False
        if checkpoint is not None:
            self._restore(checkpoint)

    def _next_output(self, next_input: int, finished: bool) -> int:
        return (
            self._output.end_sample_exclusive if finished
            else max(self._output.start_sample, min(next_input, self._output.end_sample_exclusive))
        )

    def _restore(self, checkpoint: FIRCheckpoint) -> None:
        if type(checkpoint) is not FIRCheckpoint or checkpoint.plan != self._plan:
            raise ValueError("checkpoint must match the record and analysis plan")
        start, end = self._input.start_sample, self._input.end_sample_exclusive
        tick = checkpoint.next_input
        if type(tick) is not int or not start <= tick <= end:
            raise ValueError("checkpoint input frontier is outside the input")
        if type(checkpoint.finished) is not bool or (checkpoint.finished and tick != end):
            raise ValueError("finished checkpoint requires all input")
        expected_output = self._next_output(tick, checkpoint.finished)
        if type(checkpoint.next_output) is not int or checkpoint.next_output != expected_output:
            raise ValueError("checkpoint output frontier does not match its state")
        expected_history = min(self._history_width, tick - start)
        history = checkpoint.history
        if type(history) is not tuple or len(history) != expected_history:
            raise ValueError("checkpoint has the wrong amount of FIR history")
        self._history = _samples(history)
        self._next_input = tick
        self._finished = checkpoint.finished

    def checkpoint(self) -> FIRCheckpoint:
        return FIRCheckpoint(
            self._plan, self._next_input, self._next_output(self._next_input, self._finished),
            self._history, self._finished,
        )

    def _render(self, end: int, data: tuple[ExactSample, ...], data_start: int) -> FIRBlock | None:
        start = max(self._next_input, self._output.start_sample)
        stop = min(end, self._output.end_sample_exclusive)
        if start >= stop:
            return None

        values = []
        flags = []
        for tick in range(start, stop):
            value = Fraction(0)
            unavailable = False
            edge = False
            for lag, tap in enumerate(self._plan.taps):
                if tap == 0:
                    continue
                source_tick = tick - lag
                if not self._input.start_sample <= source_tick < self._input.end_sample_exclusive:
                    edge = True
                    continue
                sample = data[source_tick - data_start]
                if sample is None:
                    unavailable = True
                else:
                    value += tap * sample
            values.append(None if unavailable else value)
            flags.append(edge)
        return FIRBlock(FrameInterval(start, stop), tuple(values), tuple(flags))

    def push(self, start: int, samples: tuple[InputSample, ...]) -> FIRBlock | None:
        if self._finished:
            raise ValueError("the FIR run has finished")
        if type(start) is not int or start != self._next_input:
            raise ValueError("give the next contiguous input interval")
        if type(samples) is not tuple or not samples:
            raise ValueError("give a nonempty sample chunk")
        end = start + len(samples)
        if end > self._input.end_sample_exclusive:
            raise ValueError("chunk extends beyond the selected input")

        data = self._history + _samples(samples)
        output = self._render(end, data, start - len(self._history))
        self._history = data[-self._history_width:] if self._history_width else ()
        self._next_input = end
        return output

    def finish(self) -> FIRBlock | None:
        """Emit any selected convolution tail once the input is complete."""
        if self._next_input != self._input.end_sample_exclusive:
            raise ValueError("complete the selected input before finishing")
        if self._finished:
            return None
        output = self._render(
            self._finish_at, self._history, self._next_input - len(self._history),
        )
        self._finished = True
        return output


@dataclass(frozen=True)
class RMSMoments:
    """Linear squared-sample evidence with disjoint evaluated intervals."""

    record: DecodedRecord
    spans: tuple[FrameInterval, ...]
    sum_squares: Fraction
    valid_count: int

    def __post_init__(self) -> None:
        if type(self.record) is not DecodedRecord or type(self.spans) is not tuple or not self.spans:
            raise ValueError("give the record and evaluated intervals")
        if not all(_contained(span, self.record.support) for span in self.spans):
            raise ValueError("keep evaluated intervals within the record")
        if any(a.end_sample_exclusive > b.start_sample for a, b in zip(self.spans, self.spans[1:])):
            raise ValueError("use ordered, disjoint measurement intervals")
        positions = sum(span.frames for span in self.spans)
        if type(self.valid_count) is not int or not 0 <= self.valid_count <= positions:
            raise ValueError("valid count must fit the evaluated intervals")
        if (type(self.sum_squares) is not Fraction or self.sum_squares < 0
                or (self.valid_count == 0 and self.sum_squares != 0)):
            raise ValueError("give a nonnegative exact square sum for the valid samples")

    @classmethod
    def measure(
        cls, record: DecodedRecord, support: FrameInterval, samples: tuple[InputSample, ...],
    ) -> RMSMoments:
        if type(support) is not FrameInterval or type(samples) is not tuple or len(samples) != support.frames:
            raise ValueError("give one sample or unavailable state per interval position")
        values = tuple(value for value in _samples(samples) if value is not None)
        square_sum = sum((value * value for value in values), Fraction(0))
        return cls(record, (support,), square_sum, len(values))

    def merge(self, other: RMSMoments) -> RMSMoments:
        if type(other) is not RMSMoments or other.record != self.record:
            raise ValueError("pool evidence for the same decoded record and channel")
        ordered = tuple(sorted(self.spans + other.spans, key=lambda span: span.start_sample))
        return RMSMoments(
            self.record, ordered, self.sum_squares + other.sum_squares,
            self.valid_count + other.valid_count,
        )

    @property
    def mean_square(self) -> Fraction | None:
        return self.sum_squares / self.valid_count if self.valid_count else None

    @property
    def rms(self) -> float | None:
        power = self.mean_square
        if power is None:
            return None
        if power > _MAX_BINARY64_SQUARE:
            raise OverflowError("RMS is outside the finite binary64 range")
        return _sqrt_binary64(power)
