# Speech intelligibility contract

## Evidence and conditions

Define the target message and the decision before you
select a measurement. Declare the language, talkers,
materials, presentation level, and acoustic condition.

| Decision | Evidence | Record |
| --- | --- | --- |
| Can the listeners recover the target speech? | Scored word, keyword, or sentence responses. | Population, task, response rubric, and correct and eligible counts. |
| How well does the recognizer transcribe the target? | Word error rate from the named recognizer. | Model and decoding settings, target and output tokens, and the scoring policy. |
| How does the path transmit speech-like intensity modulation? | Speech Transmission Index (STI) from the applicable method. | Edition, test signal, instrument, path, levels, and noise treatment. |
| How does a degraded utterance compare with its clean counterpart? | Short-Time Objective Intelligibility (STOI) on qualified paired audio. | Pair IDs, implementation and version, preprocessing, alignment, and scored support. |

For a listening test, specify which responses count as
correct. Keep trial, listener, and utterance IDs.
Report counts and an uncertainty estimate for each
condition. Account for repeated listeners and repeated
utterances in the uncertainty calculation. Declare
whether trials are matched or independent. Report each
observed or predicted value in its own units.
[IEC 60268-16](https://webstore.iec.ch/en/publication/26771) ·
[Taal et al., Sections II and III](https://ceestaal.nl/Taal%282011%29.pdf) ·
[NIST OpenASR21 evaluation plan, Sections 3 and 9](https://www.nist.gov/system/files/documents/2021/08/31/OpenASR21_EvalPlan_v1_3_1.pdf)

## Paired support

Match utterance IDs and versions. Keep the tap, channel,
clock epoch, sample rate, and usable intervals for each
record. Use timing evidence to align the media. Apply
required sample-rate or drift corrections before pairing
frames. Keep the mapping and its evidence.

For two taps on one corrected timebase, define a
constant signed offset $\ell$ by $n_d=n_r+\ell$,
where $n_r$ and $n_d$ are the reference and degraded
sample positions. A later arrival at the degraded tap
gives a positive $\ell$. Match windows with the same
length, hop, and feature definition. Verify the sign
with a known event. Preserve missing positions and
report how much of the planned comparison was usable.
[Timebase sync](../../audio-timebase-sync/SKILL.md) ·
[Loopback probe and support](../../audio-loopback-latency/references/LOOPBACK_LATENCY_CONTRACT.md#probe-and-support)

Keep the expected transcript for the full target
utterance. If a dropout is part of the test condition,
score the words it removes when the response is observed.
A missing acquisition or hypothesis record is unavailable.
An observed empty hypothesis gives a deletion for each
reference word. Retain the reason for each exclusion and
report the excluded reference support.
[Voice activity](../../audio-voice-activity/SKILL.md)

## Word error rate

Choose the scoring units and normalization rules for the
test language. Pin the recognizer, decoding settings,
tokenizer, and scorer. Align each reference and
hypothesis within its utterance.

Let $S$, $D$, and $I$ be the substitution, deletion,
and insertion counts. Use $N_{\rm ref}$ for the
reference word count. Compute

$$
\mathrm{WER}=\frac{S+D+I}{N_{\rm ref}}.
$$

Hits plus $S+D$ equals $N_{\rm ref}$. Hits plus
$S+I$ equals the hypothesis word count. Pool each
count and the reference denominators within a
condition before division. Preserve insertion errors
on observed empty-reference utterances when the
scoring policy includes them. Set WER unavailable
at a zero denominator and keep the counts. WER
can exceed one.

The fixture scorer uses unit edit costs. At equal
total cost in a dynamic programming cell, prefer the
diagonal step, then deletion, then insertion. The
diagonal is a hit for equal tokens and a substitution
otherwise. Different optimal paths can yield different
error counts by type. Pin the protocol that you use.
OpenASR21 specifies SCTK `sclite` and detailed
normalization and scoring rules for its benchmark.
[Scoring fixtures](VALIDATION_CASES.md#transcript-scoring) ·
[NIST OpenASR21 evaluation plan](https://www.nist.gov/system/files/documents/2021/08/31/OpenASR21_EvalPlan_v1_3_1.pdf) ·
[SCTK alignment methods](https://github.com/usnistgov/SCTK/blob/master/doc/sclite.htm)

## Prediction methods

Use an applicable STI method for an electroacoustic
path. The IEC method defines the test conditions
and the treatment of modulation transfer across
frequency bands. Record level and noise conditions.
Check the method limits for echo, time-varying noise,
and speech processing such as vocoders.
[IEC 60268-16:2020, corrected 2025-07](https://webstore.iec.ch/en/publication/26771)

Original STOI uses local correlations of clean and
degraded time-frequency envelopes. It uses specific
preprocessing, normalization, clipping, and averaging
rules. Use a pinned implementation and eligible paired
speech. Record the support retained by its analysis.
Check the intended distortion and use the method's
reported scale. Use matched listener data to validate a
mapping to listener responses.
[Taal et al., Section II](https://ceestaal.nl/Taal%282011%29.pdf)

### Single-band modulation probe

For a normalized causal exponential energy kernel
with a time constant $\tau$ seconds, the continuous
modulation transfer magnitude at $f_m$ Hz is

$$
M_c=\frac{1}{\sqrt{1+(2\pi f_m\tau)^2}}.
$$

Independent, stationary, unmodulated noise adds
mean power to the same band. With speech power
$P_s>0$ and noise power $P_n\geq0$, multiply
the kernel magnitude by $P_s/(P_s+P_n)$ to get
the relative modulation depth transfer in this
model. Use the same power units for both inputs.

At a kernel sample rate $f_s$, use weights
$(1-a)a^n$ for $n\geq0$, where
$a=\exp[-1/(f_s\tau)]$. With $\Omega=2\pi f_m/f_s$,
the infinite response magnitude is

$$
M_d=\frac{1-a}{\sqrt{(1-a)^2+4a\sin^2(\Omega/2)}}.
$$

For the first $N$ terms, multiply $M_d$ by
$|1-a^N e^{-jN\Omega}|$. The omitted mass $a^N$
bounds the truncation error in both the complex
response and its magnitude. Use an exponential
minus one operation for small decay arguments.
Reduce the angle modulo a turn before taking a
sine. Compare the continuous, infinite discrete,
and finite discrete values under the declared
sample rate and support.
[Modulation fixtures](VALIDATION_CASES.md#single-band-modulation)

### Paired envelope probe

Use Pearson correlation on a declared window of
paired envelope samples or frames. Center each
vector over that same support. Divide the sum of
the paired deviation products by the square root
of the product of the two sums of squared
deviations. Require complete paired support for
this probe, at least two pairs, and positive
variance in both vectors. Record unavailable
support and zero variance. Multiplying one envelope
by a positive constant preserves the correlation.
Report the level with the listening condition.
[Correlation arithmetic](../../audio-cross-correlation/references/CROSS_CORRELATION_CONTRACT.md) ·
[Support fixtures](VALIDATION_CASES.md#paired-envelope-support)

## Offline reference

[Reference](../scripts/reference_speech_intelligibility.py) ·
[Regression checks](../../../tests/test_audio_speech_intelligibility_reference.py)

The scorer takes normalized tokens and explicit
unavailable rows. It retains every input record
and pools available utterance counts within one
named condition. It supports up to 512 tokens on
each side of an utterance and 4,096 trials. The sum
of the alignment grid areas, including the two
empty-prefix edges, is limited to 1,048,576 cells.

The paired probe takes a selected envelope
component on the shared feature grid. Each track
identifies the utterance and channel. Supply a
common corrected clock epoch, one signed integer
sample offset, and the source of that offset.
The computed frame starts must coincide with the
degraded grid. The result retains every requested
pair, including missing or unready frames. It
uses the cross-correlation reference for centered
scoring and keeps its signed squared ratio.

The modulation probe returns the continuous and
sampled single-band magnitudes and the optional
finite response and omitted mass. Its small-angle
and small-decay approximations apply at or below
$2^{-52}$. Magnitudes and omitted mass use
binary64 output. The analytical truncation bound
applies before numerical rounding.

Use these probes to check arithmetic and alignment.
Use the named standards or predictors for STI and
STOI results. Use observed responses to evaluate
listener or recognizer performance.
