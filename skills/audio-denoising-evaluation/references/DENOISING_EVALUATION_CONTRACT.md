# Denoising evaluation contract

[Test design](#test-design) ·
[Support and baseline](#support-and-baseline) ·
[Controlled measurements](#controlled-measurements) ·
[Listening and reporting](#listening-and-reporting) ·
[Offline reference](#offline-reference)

## Test design

Define the target, the noise and other interference, and the expected use.
For a controlled test, retain the clean target $s$, applied noise contribution
$v$, noisy input $x$, and processed output $y$ at named taps. Record gain,
amplitude units, sample rate, and ordered channel IDs. Declare how you set
the input SNR, including the activity mask and time and frequency support.
Measure $S/V$ from the known target and noise on that support. Keep
the applied noise gain with the mixture definition.
[Noise and SNR](../../audio-noise-snr-sinad/SKILL.md)

Choose evaluation intervals and target activity from references or an
independent annotation. Include stationary and intermittent noise, quiet
speech, short target events, and inactive intervals. Keep held-out speakers
and noise recordings separate from training and tuning material. For a
published benchmark, record its release, split, preprocessing, and scorer.
[Voice activity](../../audio-voice-activity/SKILL.md) ·
[DNS Challenge](https://github.com/microsoft/DNS-Challenge)

## Support and baseline

Use the unprocessed input as the baseline. Define a half-open interval on
its sample clock. Record a signed map to each other tap. With
$n_c=n_x+\ell$, a positive $\ell$ selects a later capture coordinate.
Verify it with a known marker. Keep the measured processor delay in the
result when the score compensates for delay. For live use, record lookahead,
output availability, and dropouts separately.
[Loopback latency](../../audio-loopback-latency/SKILL.md) ·
[Timebase sync](../../audio-timebase-sync/SKILL.md) ·
[Channel mapping](../../audio-channel-mapping/SKILL.md)

Measure the raw mean-square error of $x-s-v$ across all frames and channels
in the requested interval. Qualify it against a declared tolerance in
squared signal units. Keep the construction residual when a window fails.
Require complete common support for the paired measurements. Record
coverage and gap positions. An observed zero contributes a measured
sample. An absent sample reduces support. A complete diagnostic window
can qualify on its own support. Keep its scope distinct from the
whole-unit result.

## Controlled measurements

### Target preservation

Use the same alignment, channels, and target support for the input and the
output scores. Declare the DC policy and use one joint signed gain when
scoring all declared channels together. Follow the shared SI-SDR projection
rules. Report the two SI-SDR values, raw target error, and signed gains.
Report SI-SDR improvement when both values are finite. Keep mute, silence,
infinite results, and missing support visible in the counts.
[Source separation measurements](../../audio-source-separation/references/SOURCE_SEPARATION_CONTRACT.md#source-measurements)

### Component attribution

When the clean and noise contributions are known, fit each observed signal
in the same basis. For response $z$, use $z=a s+b v+e$. Let
$S=\langle s,s\rangle$, $V=\langle v,v\rangle$, $C=\langle s,v\rangle$,
$p=\langle s,z\rangle$, and $r=\langle v,z\rangle$. Use aligned raw
samples across all frames and channels.

$$
D=SV-C^2,\qquad
a=\frac{Vp-Cr}{D},\qquad
b=\frac{Sr-Cp}{D}.
$$

With positive $S$ and $V$, check $D/(SV)$ against the declared lower
bound. Record the bound and normalized determinant. Reject a singular pair.
With a qualified pair, report both signed coefficients and
$\operatorname{MS}(e)$. For orthogonal components the fit reduces to
independent projections. When only one component has energy, use the
single projection onto that component. When both components are zero,
all observed power is outside the supplied basis.

Record the target coefficient $a_y$ and its level $20\log_{10}|a_y|$
relative to the clean target. An exact zero coefficient has level
$-\infty$ dB. For the noise component, report
$20\log_{10}|b_x/b_y|$ with nonzero coefficients. A nonzero $b_x$
and zero $b_y$ give $+\infty$. Mark attenuation unavailable when $b_x$
is zero or one coefficient is unavailable. Use the measured input
coefficient when the construction tolerance allows a difference from
the nominal mix.

The joint target coefficient and the SI-SDR projection gain can differ
for correlated bases. The residual $e$ measures output power outside
the supplied span. Distortion within that span can affect the
coefficients. Retain raw target error and review audible artifacts
as separate evidence. Keep the component fit and power measurements
on raw samples when the SI-SDR policy removes the mean.

### Inactive-target intervals

On confirmed inactive-target support, report the input and output total
mean square and $10\log_{10}(\mathrm{MS}_{in}/\mathrm{MS}_{out})$.
A positive input and zero output give $+\infty$ dB. With zero input
power, report the ratio as unavailable and retain output power.
Total output power includes artifacts. For recorded conditions
with a nonzero reference floor, declare the activity rule and
the scope of the noise estimate. Keep valid quiet speech separate
from inactive-target intervals.

## Listening and reporting

With no clean reference, use listener evidence or a predictor with
documented agreement on the intended domain. ITU-T P.835 (07/2026)
uses distinct listener ratings for speech signal (SIG), background
noise (BAK), and overall quality (OVRL). Record the protocol edition,
listening level policy, and test conditions. Carry any raw gain
change into the paired report. Record DNSMOS P.835 as a prediction
with its model version and preprocessing. Use separate intelligibility
evidence when speech understanding is a requirement.
[ITU-T P.835](https://www.itu.int/rec/T-REC-P.835-202607-I/en) ·
[DNSMOS P.835](https://resourcecenter.ieee.org/conferences/icassp-2022/spsicassp22vid1659) ·
[Perceptual quality](../../audio-perceptual-quality/SKILL.md) ·
[Speech intelligibility](../../audio-speech-intelligibility/SKILL.md)

Report each result with its time, activity, and noise condition. Show
the quiet-target and noise-only windows as well as the full-record score.
Record the aggregation weights and the counts of complete, missing,
finite, and unavailable results for each measure. Use held-out audio
when comparing a processor's acoustic performance.

## Offline reference

[Reference](../scripts/reference_denoising_evaluation.py) ·
[Validation cases](VALIDATION_CASES.md) ·
[Regression checks](../../../tests/test_audio_denoising_evaluation_reference.py)

The reference evaluates supplied tracks on one clock with the same rate,
units, and ordered channels. Supply up to 4,096 frames per track or
requested interval, and up to sixteen diagnostic intervals within the
request. Use ordered capture windows to preserve gaps. Supply integer
offsets with their evidence IDs and retain a measured processing delay
separately when available. Each interval requires a qualified raw input
sum and complete paired support. Compare the normalized determinant to the
declared floor with equality allowed for a nonsingular pair. Sample
coordinates, energies, and fits are exact for the supplied sample values.
Finite dB results use floating-point logarithms. The reference measures
waveforms. Use the listening protocol or qualified predictor to obtain
perceptual evidence.
