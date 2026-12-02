# Audio real-time integration contract

[Callback timing](#callback-timing) ·
[Record handoff](#record-handoff) ·
[Source support and shutdown](#source-support-and-shutdown) ·
[Host verification](#host-verification) ·
[Offline reference](#offline-reference)

## Callback timing

Identify the host, device, stream mode, sample rate, callback
size policy, and timing clocks. A callback with $N$ frames at
rate $f_s$ represents $N/f_s$ seconds of stream time. Use the
host contract and scheduling evidence to determine the actual
deadline. Buffer adaptation can change the callback size and
the available processing time.

Record start $s$, finish $f$, and deadline $d$ on one clock.
Record release time $r$ when the host supplies it. Calculate

$$
T_{\rm work}=f-s,\qquad T_{\rm delay}=s-r,\qquad M=d-f.
$$

A negative margin $M$ gives a miss. A low mean work time can
hide a missed deadline. If the deadline is unavailable, keep
the observed duration and mark the margin and miss state
unavailable. Keep each host timestamp's role. For example,
PortAudio has times for callback invocation, capture of the
first input sample, and presentation of the first output sample.
[PortAudio callback contract and timing](https://portaudio.com/docs/v19-doxydocs/portaudio_8h.html)

## Record handoff

Preallocate the callback work space and queue storage before
starting the stream. Bound the callback work for the largest
supported block and measure its margin at the shortest deadlines.
Move blocking operations, file output, UI updates, and unbounded
analysis to a worker. Fill the required output for each callback
path. If a required audio input is unavailable, use the declared
audio fallback and retain its provenance.
[PortAudio callback guidelines](https://portaudio.com/docs/v19-doxydocs/writing_a_callback.html) ·
[Stream buffering and playout](../../audio-stream-buffering/references/STREAM_BUFFER_CONTRACT.md)

An optional analysis handoff can drop a record when it cannot
reserve space. Keep that decision independent of the audio
path. Budget capacity in complete records and bytes per record.
Include metadata, the largest supported frame count, channel
layout, and the time until a held slot can be released. Check
burst backlog and sustainable worker throughput. A larger
queue can absorb a longer burst and increase delivery age.

Assign the single producer and single consumer fixed roles.
Use a transport with a publication and reclamation protocol
valid on the host.

| Step | Ownership rule |
| --- | --- |
| Reserve | The producer takes enough free space for the complete record. |
| Publish | The producer fills the payload and metadata before making the record readable. |
| Read | The consumer acquires the published record and retains the slot while reading it. |
| Reclaim | The consumer releases the slot after its last read. The producer can then reuse it. |

For a byte ring, account for frames, byte counts, wrap, and
partial operations. Publish only when the complete record can
be read. Use the runtime's synchronization guarantees for
visibility of writes and completion of reads. A held slot counts
against capacity. A drop-newest policy leaves held and queued
records intact. The source cursor still advances across the
omitted block.
[JACK ring buffer contract](https://jackaudio.org/api/ringbuffer_8h.html)

## Source support and shutdown

Keep the source clock, epoch, tap, rate, channel order, half-open
interval $[a,b)$, and validity with each record. Compute source
intervals from observations at the producer. A cursor that only
counts worker deliveries hides missed support. Carry validity
for any known synthetic, invalid, or unavailable spans. Label
uncertainty when host status gives no exact affected interval.
[Timebase](../../audio-timebase-sync/references/TIMEBASE_CONTRACT.md) ·
[Dropout and coverage](../../audio-dropout-detection/references/DROPOUT_DETECTION_CONTRACT.md#source-coverage)

Track host audio underflows and overflows, analysis queue
drops, and analysis-result delivery age independently. Check
what each event says about its own tap. A queue drop has
an observed source interval. A host xrun needs source
coordinates or exact loss metadata to locate a gap. If an
analysis window crosses missing support, break its continuity
or report the result under a declared partial-support policy.
Keep the source epoch across a queue drop when the source
clock and configuration continue.

Close the producer and communicate a terminal watermark with
the epoch, final observed exclusive end, and loss counters.
Use a path that can deliver this record when the analysis
queue is full. Let the consumer finish its current read and
drain every published record before finalizing coverage. A
live cursor ahead of the last read may include pending records.
After drain, compare delivered intervals against the observed
support. The final boundary exposes a drop after the last
delivered interval.

For a contiguous observed span of length $N_{\mathrm{obs}}$,
report the dropped intervals, delivered frame count
$N_{\mathrm{del}}$, and delivery coverage
$N_{\mathrm{del}}/N_{\mathrm{obs}}$ if $N_{\mathrm{obs}}>0$.
This fraction describes delivery of callback-tap frames.
The validity carried by the delivered records determines
their usable measurement support. Keep delivery coverage
unavailable for an empty span. Reconcile the known omissions
with the loss counters.

Give a restart, seek, or relevant rate or channel change a
fresh epoch. Report the old epoch's final coverage separately.
Return or retire any live references before reusing their
storage.

## Host verification

Exercise the smallest and variable supported callback sizes,
room for the largest payload, queue wrap and saturation, a
stalled worker, and stop and restart. Check the output during
each case. Confirm each full-queue decision and incomplete
worker window in the analysis report. Verify the target
transport's publication and reclamation ordering under
concurrent load.

Report host, device, supported configuration, workload,
trace length, and instrumentation overhead. Give callback
duration and margin distributions, worst observed values,
miss counts, host xrun counts, queue high-water occupancy,
dropped support, and delivery age. Use a bounded observation
path on the callback. Qualify the result by host, workload,
and observed duration.

For delivery age, state the source anchor and record when
the result becomes available. Use a common clock or a
validated clock mapping before subtraction. State whether
the anchor is the first sample, an aperture center, or the
exclusive end. Measure physical round-trip delay by loopback
when the task calls for it.
[Loopback latency](../../audio-loopback-latency/SKILL.md) ·
[Validation cases](VALIDATION_CASES.md)

## Offline reference

[Reference](../scripts/reference_realtime_integration.py) ·
[Regression checks](../../../tests/test_audio_realtime_integration.py)

Run the focused test from the repository root. It loads the
related reference modules used by the fixture.
[Reference fixture instructions](../../INDEX.md#run-audio-reference-fixtures)

```sh
python3 -m unittest discover -s tests -p 'test_audio_realtime_integration.py' -v
```

Supply one invocation's observed timestamps on a named clock.
The reference evaluates nominal duration, execution cost,
start delay, and deadline margin with exact rational
arithmetic for the supplied values. A missing deadline
yields an unavailable miss state.

Replay one source epoch with contiguous callback-tap offers.
Each offer gives a complete descriptor. The configured
capacity bounds the occupied descriptors. A claim holds its
slot. A release completes the read and makes the slot
available. A full queue drops the new descriptor while the
source cursor advances. The producer's stop returns its
terminal watermark. The consumer records gaps as it releases
later intervals and closes any trailing gap after drain.
Start another handoff for a new epoch.

The script verifies timing arithmetic and the supplied event
order. Audio output, concurrent memory visibility, device
timestamps, and observed deadline compliance require the
target system.
