# Source separation contract

[Task definition](#task-definition) ·
[Support and reconstruction](#support-and-reconstruction) ·
[Source identity](#source-identity) ·
[Source measurements](#source-measurements) ·
[Reporting](#reporting) ·
[Offline reference](#offline-reference)

## Task definition

Record the mixture tap and how it was made,
the output and reference taps, target source
IDs, expected source roster, and evaluation
unit. State whether targets add to the
mixture in raw sample units. Include any
residual or effects stem that belongs in
the sum. Declare named outputs or anonymous
streams and the duration over which their
identity must persist.

Use the available evidence about the sources
to choose a separator. For example, a stem
model requires targets that match its training
taxonomy. A spatial separator requires usable
channel cues. For a time-frequency mask, check
the effect of phase and synthesis on the output.
When the separator runs in a stream, record its
lookahead, output latency, and boundary behavior.

Record the corpus version and split. Keep
material derived from one song, original
recording, or session in the same split when
that group defines independence. Use held-out
material for system comparisons. Record the
release, stem definitions, and scorer when
using a published benchmark.
[Source and group splits](../../audio-sound-classification/references/SOUND_CLASSIFICATION_CONTRACT.md#source-and-group-splits) ·
[MUSDB18 dataset](https://sigsep.github.io/datasets/musdb.html)

## Support and reconstruction

Use one half-open interval on the mixture
sample clock. Record sample rate, origin,
clock, tap, signal units, and ordered
channel IDs. Apply a declared map to each
source. With $n_c=n_m+\ell$, mixture
coordinate $n_m$ selects capture coordinate
$n_c$. A positive $\ell$ selects a later
capture coordinate. Verify sign and offset
with a marker. Correct clock drift, rate,
or channel differences before evaluation.
[Timebase sync](../../audio-timebase-sync/SKILL.md) ·
[Channel mapping](../../audio-channel-mapping/SKILL.md) ·
[Loopback latency](../../audio-loopback-latency/SKILL.md)

Record requested and observed support for
each source. A whole-unit pair needs every
requested frame in both signals. Report
partial coverage as unavailable for that
pair. Use zero values only for observed
zero samples.

For an additive task, compute the raw
reference-sum and estimate-sum residuals.

$$
r_{\mathrm{ref}}=m-\sum_i s_i,\qquad
r_{\mathrm{est}}=m-\sum_j\hat{s}_j.
$$

Report mean-square residual over all frames
and channels in the interval, in squared
signal units. Use aligned samples before
mean removal or gain projection. Qualify
the full reference sum against a declared
tolerance before reporting source scores.
If reference support is incomplete or the
sum exceeds the tolerance, withhold those
scores. Retain available reconstruction
diagnostics.

Compute estimate closure with every submitted
stream that belongs to the mixture. Include
unpaired streams. A known omitted output
adds no waveform. If a submitted stream has
a gap in support, report the sum error as
unavailable on that interval. A matching sum
can coexist with incorrect source identity.

## Source identity

For named stems, use the declared labels.
Keep the mapping when the signal is inactive
or the waveform would score higher against
a different target. Report every missing
label and extra stream. For anonymous outputs,
choose one mapping on the complete evaluation
unit and keep it in each diagnostic window.

The offline profile uses active, complete
streams. Find the largest one-to-one matching
of eligible streams. Among those matchings,
maximize the sum of $q$ across pairs.

$$
q(s,\hat{s})=
\frac{\langle s,\hat{s}\rangle^2}
{\langle s,s\rangle\langle\hat{s},\hat{s}\rangle}.
$$

Compute $q$ after the declared DC treatment
over all paired channels. It is a finite
fraction in $[0,1]$. A selected pair with
$q=0$ is orthogonal. Use SI-SDR to report the
quality of selected pairs. Report all
unpaired IDs and their observed states.
If several assignments attain the same
objective, flag ambiguity and select the
lexicographically first list of reference
and estimate ID pairs in reference ID order.
For a benchmark comparison, use its
assignment, score, and tie policy.

## Source measurements

Use the same support and channel layout for
each target, its estimate, and the mixture
baseline. Declare the DC policy. If it
removes the mean, remove the mean in each
channel of each signal over the score
interval. Compute one joint signed gain
across all declared channels.

$$
\alpha=\frac{\langle s,\hat{s}\rangle}{\langle s,s\rangle},
\quad P=\|\alpha s\|^2,\quad
R=\|\hat{s}-\alpha s\|^2,\quad
\mathrm{SI\!-\!SDR}=10\log_{10}(P/R).
$$

Keep raw and effective signal energies,
$\alpha$, $P$, $R$, and raw per-target
mean-square error. Use raw error and signed
gain to diagnose level or polarity when
the score indicates a proportional match.
[SI-SDR definition and rationale](https://www.merl.com/publications/TR2019-013)

| Score condition | Result |
| --- | --- |
| Incomplete paired support | Unavailable. Keep the observed support. |
| Zero effective reference energy | Projection undefined. Distinguish observed zero from DC-only reference support. |
| Positive reference energy and zero effective estimate energy | Gain zero. SI-SDR unavailable because $P=R=0$. Keep the estimate state and raw error. |
| $P>0$ and $R=0$ | $+\infty$ dB. Retain the signed gain. |
| $P=0$ and $R>0$ | $-\infty$ dB. |
| $P>0$ and $R>0$ | Finite SI-SDR in dB. |

For confirmed inactive targets with
complete, observed zero support, report
the estimate's raw mean square as leakage.
For recorded material with nonzero noise,
declare how you determine target inactivity
and the leakage floor. Keep leakage
measurements on their own observed support.

Use the unmodified mixture as the baseline
estimate with the same metric policy.
Report SI-SDR improvement as the separated
score minus the mixture score when both
are finite. Otherwise report the two
score states and keep improvement
unavailable under this profile.

## Reporting

Publish the task and alignment provenance,
source assignment, coverage, reference-sum
qualification, estimate-sum residual, and
per-target results against the baseline.
Report counts for missing, extra, inactive,
finite, infinite, and unavailable results
as appropriate to each measure. Document
any averaging, weighting, or finite limit
and its eligible support.

Check identity swaps and bleed on aligned
diagnostic windows with the fixed mapping.
Listen at matched presentation level to
locate audible artifacts. Check gain,
polarity, and raw error on the original
outputs. Use a held-out split to compare
separators under the same targets, taps,
and time, channel, and level policies.
[Perceptual quality](../../audio-perceptual-quality/SKILL.md) ·
[Validation cases](VALIDATION_CASES.md)

## Offline reference

[Reference](../scripts/reference_source_separation.py) ·
[Regression checks](../../../tests/test_audio_source_separation_reference.py)

Supply a complete mixture capture and up to
six contiguous captures per side on a
common clock, rate, and ordered layout. The
mixture window defines the evaluation unit.
A capture can cover up to 1,024 frames and
eight channels. Supply an integer offset for
each stem and up to sixteen diagnostic
intervals within the mixture. Qualify the
additive reference sum on the full unit
before source scoring. Report local
reconstruction values for each diagnostic
window with the same mapping.

Set a nonnegative reference-sum tolerance
for an additive task. Use `None` for a task
that does not assert additive references.
Supply all returned streams that belong to
the mixture. Qualify the source roster,
tap provenance, reference activity, and
alignment from the task evidence. This
bounded evaluator uses exact projection,
alignment, and assignment arithmetic on
the supplied samples. The finite dB values
use floating-point logarithms. The fixtures
verify the evaluator. Use real held-out
outputs to measure a separator.
