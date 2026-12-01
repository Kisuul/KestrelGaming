# Audio offline analysis contract

[Record and support](#record-and-support) ·
[Filtering and framing](#filtering-and-framing) ·
[Restart and reduction](#restart-and-reduction) ·
[Offline reference](#offline-reference)

## Record and support

Identify the input by an immutable version or content digest.
Record the decoder and analysis versions and options, channel
order, sample rate, clock origin, tap, and trim rule. Check
decoder priming, padding, and the presentation interval before
labeling samples. Keep the requested interval, observed support,
and boundary extension with the result. Use half-open sample
intervals and retain absolute coordinates.
[Codec presentation timing](../../audio-codec-artifacts/references/CODEC_ARTIFACTS_CONTRACT.md#presentation-timing) ·
[Sample clock](../../audio-timebase-sync/references/TIMEBASE_CONTRACT.md#coordinates-and-units) ·
[Analysis provenance](../../audio-analysis-provenance/SKILL.md)

| Crop policy | Input and output rule |
| --- | --- |
| Whole-record crop | Obtain the state and support for the declared record. Select the requested output ticks from that result. |
| Isolated interval | Treat the selected input as its own record for boundary calculations. Apply its declared edge rule and retain the original sample coordinates. |

A whole-record crop can need input earlier than its first output
tick and later than its last output tick. Determine history and
lookahead from the method. A causal FIR with $M$ taps has up to
$M-1$ frames of history. A centered window or reverse pass can
need future samples. Use the decoder's actual seek and trim
behavior when obtaining that context. When source samples are
unavailable, preserve their support and mark dependent results
unavailable or apply a declared partial-result policy.
[Source coverage](../../audio-dropout-detection/references/DROPOUT_DETECTION_CONTRACT.md#source-coverage)

## Filtering and framing

For a causal FIR, use

$$
y[n]=\sum_{k=0}^{M-1}h[k]\,x[n-k].
$$

Carry prior input samples or equivalent filter state across
each internal chunk boundary. For an IIR, carry the state of
the actual filter realization. Apply extension and initialization
at the declared record edges or at an explicit reset. Keep
synthetic samples and affected outputs identifiable.

For overlap-add, calculate the linear convolution of each
$B$-frame input block with the $M$ taps. With an FFT, use a
transform length at least $B+M-1$. Add each partial result at
the block's original start tick. Keep pending sums until all
contributions for an output tick are known. A circular result
with a shorter transform can wrap the tail into the beginning.
[SciPy overlap-add](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.oaconvolve.html) ·
[Convolution output modes](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.fftconvolve.html)

For a nonempty $N$-frame input starting at $o$ and zero
extension, declare the output extent before selecting a crop.

| Output policy | Extent |
| --- | --- |
| Causal prefix | $[o,o+N)$ |
| Full convolution | $[o,o+N+M-1)$ |

The full policy includes $M-1$ tail positions. The input end
and the output end are separate boundaries. Emit or retain
the requested tail once. Give each output tick a single owner
even when several input blocks contribute to it.

For a complete-frame grid with width $W$ and hop $H$, anchor
frame starts at $o+qH$. The sample-coordinate center of a frame
starting at $s$ is $s+(W-1)/2$. Keep the grid through chunking
and restart. One ownership rule assigns a frame to the output
range containing its start. A frame can require input from
more than one chunk even when one range owns it. Apply the
declared incomplete-aperture and validity rules at actual
record edges and gaps.
[STFT frame geometry](../../audio-spectrogram-waterfall/references/STFT_WATERFALL_CONTRACT.md#frame-geometry)

A forward-backward filter runs both directions. For a real
linear filter away from edge effects, the combined magnitude
is the square of the single-pass magnitude. It can produce
output before a transient. Declare the edge extension and the
initialization method for the finite record. Use the same
causal method and support when comparing with streaming.
[SciPy forward-backward filtering](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.filtfilt.html) ·
[Real-time integration](../../audio-realtime-integration/SKILL.md)

## Restart and reduction

Bind each checkpoint to the input, decoder, analysis
configuration, and selected ranges. Record the next input
position, next output position, filter or frame state, pending
tail or overlap contributions, and reducer state. Record the
committed output ranges. Check the state and terminal phase
on resume, including at the end of input.

Commit the output range and the corresponding state together,
or reconcile a retried range by its identity and contents before
advancing. Reject changed input or configuration. Check that a
replay emits every expected tick or frame once and preserves the
same values, validity, and labels as a continuous run. Verify
persistence with the actual seek, storage, and failure paths.
[Reference validation](../../audio-reference-validation/SKILL.md)

For record-wide unweighted RMS of the selected valid samples,
keep $S=\sum_i x_i^2$ and the valid count $C$. Combine these
quantities over disjoint source positions, then calculate
$\sqrt{S/C}$ for $C>0$. Count observed zeros. Exclude missing
samples and report their support. Return unavailable for
$C=0$. Keep the selection, unit, and sample basis with the
moments. When a method uses a global gate or percentile,
preserve the data or sufficient state required by that method.
Verify the error budget across partitions and merge orders.
[RMS measurement](../../audio-rms-crest-factor/SKILL.md)

## Offline reference

[Reference](../scripts/reference_offline_analysis.py) ·
[Validation cases](VALIDATION_CASES.md) ·
[Regression checks](../../../tests/test_audio_offline_analysis.py)

Run the focused test from the repository root. It loads the
related reference modules used by the fixture.
[Reference fixture instructions](../../INDEX.md#run-audio-reference-fixtures)

```sh
python3 -m unittest discover -s tests -p 'test_audio_offline_analysis.py' -v
```

Supply one channel of a declared decoded record. Choose the
whole record or an isolated input interval, prefix or full
convolution, and an optional output selection. Offer consecutive
sample chunks. The causal FIR keeps exact rational history.
An explicit unavailable input makes any output that depends
on it through a nonzero tap unavailable. Each emitted block
has an absolute interval and flags for outputs with a nonzero
tap that uses zero extension. Keep the plan with the blocks.

Retain the checkpoint with its committed output ranges.
The replay records the effective plan, input and output
frontiers, history, and terminal phase. Completing the input
still permits a pending full tail. Finish after receiving the
selected input. A restored completed state emits no additional
tail. Bind saved state to the decoded input and output ledger
in the storage implementation.

RMS moments keep evaluated intervals, exact squared sums,
and valid counts. Offer unavailable states at excluded sample
positions. Merge disjoint evidence from the same record and
channel. The final RMS rounds to binary64 when it is within
range. Treat sample membership and validity separately from
arithmetic precision.

The reference exercises finite FIR and RMS cases on supplied
samples. The linked STFT reference supplies the complete-frame
grid check. Verify decoder support, other filter realizations,
and restart durability with the implementations in use.
