# Perceptual quality contract

## Methods and conditions

Define the choice that the results will support. State
the material, listening population, impairment, and
range of quality that the test must cover.

| Decision | Method | Evidence to keep |
| --- | --- | --- |
| Rate speech transmission quality. | Choose a subjective procedure from ITU-T P.800. | Task, speech material, route, scale, level, and listener population. |
| Assess small audio impairments. | ITU-R BS.1116-3 uses three stimuli with a hidden reference. | Qualified listeners, impairment-sensitive material, reference controls, and playback conditions. |
| Compare several versions at intermediate quality. | ITU-R BS.1534-3 defines MUSHRA with multiple stimuli, a hidden reference, and anchors. | Common material, reference, anchors, rating scale, and assignment. |
| Estimate quality from matched reference and degraded audio. | Select a full-reference predictor validated for the intended material and impairments. | Tool release, model, mode, input support and transformations, and score name. |

Use the presentation, blinding, and order controls
specified by the procedure. Record clip and listener
assignments, repeats, exclusions, and calibrated playback
levels. Keep the rating scale and whether larger or
smaller values indicate better quality. Use the MOS
terminology that matches the task and source.
[P.800 (08/96)](https://www.itu.int/rec/T-REC-P.800-199608-I/en) ·
[P.800.1 (07/16)](https://www.itu.int/rec/T-REC-P.800.1-201607-I/en) ·
[BS.1116-3](https://www.itu.int/rec/R-REC-BS.1116-3-201502-I/en) ·
[BS.1534-3](https://www.itu.int/rec/R-REC-BS.1534-3-201510-I/en)

## Comparison path

Record clip and system IDs, signal versions, taps,
channel identities, units, rates, and clock epochs.
Declare the requested and observed intervals. Use
known timing evidence to align the captures.

With a constant signed offset $\ell$ on a corrected
common clock, pair reference sample $n$ with degraded
sample $n+\ell$. A later degraded arrival gives a
positive offset. Resolve rate and drift corrections
before this integer-sample comparison. Verify the sign
with a known event.
[Timebase](../../audio-timebase-sync/SKILL.md) ·
[Loopback probe and support](../../audio-loopback-latency/references/LOOPBACK_LATENCY_CONTRACT.md#probe-and-support)

Record gain adjustment, resampling, downmix, and any
cropping. Compensate measured acquisition offsets.
Preserve gain, timing, and spatial changes that are
part of the test objective. Compare the source-channel
and transformed signals when a transform can remove
part of an impairment.

ViSQOL documents input rates of 48 kHz for audio mode
and 16 kHz for speech mode. It compares a mono mix.
Pin the release, mode, model, and score mapping.
Check any alignment and support selection in that release.
Report its prediction as MOS-LQO. Include a known
degradation to check the comparison path. Check predictor
performance against listening evidence from the intended
material and impairments.
[ViSQOL guidelines](https://github.com/google/visqol#guidelines)

## Paired error

Use signed differences $e_c[n]=y_c[n+\ell]-x_c[n]$ on
the paired samples in channel $c$. For a complete
nonempty interval $S$, compute

$$
P_{c,S}=\frac{1}{|S|}\sum_{n\in S}e_c[n]^2,\qquad
L_{c,S}=10\log_{10}(P_{c,S}/P_0).
$$

Use positive $P_0$ in the same squared amplitude units.
State the reference for the dB value. Measured zero
power has level $-\infty$. Use unavailable power and
level when the requested support is incomplete.

Choose an interval and the full-window width before
checking the results. Use disjoint windows anchored
at the requested start. Record the reference, degraded,
and paired counts for the whole interval and for
each window. Report an incomplete window with its
coverage. Find the highest power across complete
full-width windows and retain ties. Keep the partial
trailing interval and its coverage. Include it in
whole-interval power when the full request is covered.

Keep original channel results when a named mix is
also useful. Apply the matrix to the signed residuals
before measuring mix power. For a matrix row $w$
and residual second moments
$C_{ij}=|S|^{-1}\sum_{n\in S}e_i[n]e_j[n]$,
the mix power is $w^{\mathsf T}Cw$.
Report the source-channel mean power as its own
statistic. Power and window location help locate an
impairment. Its audibility depends on the content and
presentation conditions.
[Downmix power](../../audio-surround-analysis/references/SURROUND_ANALYSIS_CONTRACT.md#headroom-and-power) ·
[Error fixtures](VALIDATION_CASES.md#error-and-support)

## Rating aggregation

Declare the target clip and listener mix, scoring
scale, aggregation rule, and policy for missing trials.
Keep each trial ID with system, clip, listener, and
rating or reason for absence. Report observed and
absent counts and means for each system and clip.

The pooled mean gives equal weight to each observed
rating. For a fixed clip mix, give each system the
same planned nonnegative weights $w_j$ with a positive
sum. For the observed mean $\bar r_{s,j}$ in system
$s$ and clip $j$, compute

$$
Q_s=\frac{\sum_j w_j\bar r_{s,j}}{\sum_j w_j}.
$$

Use one mean for each positive-weight clip. If a
required cell has no observations, withhold $Q_s$.
Report the fraction of planned weight with observed
means. Use the declared weights for every system.
If the design calls for a common subset, declare its
rule and report the new support.

Choose an uncertainty method for the actual test
design. Keep listener and clip identities in the
analysis of repeated ratings. Report the unit of
replication and the eligible counts behind a
comparison. Define the scope of any result from a
particular listener group or clip set.
[Rating fixtures](VALIDATION_CASES.md#rating-weights)

## Offline reference

[Reference](../scripts/reference_perceptual_quality.py) ·
[Regression checks](../../../tests/test_audio_perceptual_quality_reference.py)

The paired reference accepts bounded tracks of
ordered, nonoverlapping captures on one corrected
epoch. Each track and analysis interval can cover
up to 4,096 frames. Taps can use different orders
for the same channel labels. The mix uses the
reference channel order. Supply the signed offset
and its evidence. Gaps remain in the coverage
counts. The reference reuses the pack's exact
second-moment calculation for linear mix power.

The rating summary accepts a declared study, method,
rating scale, and shared clip weights. It takes up
to 4,096 scored or explicitly absent trials. It
retains trial IDs and target weight coverage.
Use the fixture arithmetic to check data handling.
Use the selected listening procedure or qualified
predictor for quality evidence.
