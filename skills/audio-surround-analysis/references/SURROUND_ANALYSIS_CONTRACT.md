# Surround analysis contract

[Measurement boundaries](#measurement-boundaries) · [Routing checks](#routing-checks) ·
[Headroom and power](#headroom-and-power) · [Bass paths](#lfe-and-bass-management) ·
[Output comparison](#output-comparison) · [Offline reference](#offline-reference)

## Measurement boundaries

Name the decoded source and the output
tap. Record the format, renderer, layout
profile, and speaker geometry. Keep the
ordered channel identities and the units.
Retain the sample rate, clock, epoch, and
valid frame interval. Identify the stage
where each measurement was made. A decoded
bed, render bus, device feed, and acoustic
measurement describe different stages.

Use the format's ordering rule. For
WAVEFORMATEXTENSIBLE, read the channel mask
in increasing set-bit order. Record both
the channel count and the labels. Retain
unassigned channels under discrete
identities until their destinations are
established. For the renderer geometry, use
the layout edition in the project profile.
[WAVEFORMATEXTENSIBLE](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/ksmedia/ns-ksmedia-waveformatextensible) ·
[BS.775-4](https://www.itu.int/rec/R-REC-BS.775/) ·
[BS.2051-3](https://www.itu.int/rec/R-REC-BS.2051-3-202205-I/en)

## Routing checks

Check the ordered labels and representation
against the declared matrix. Use an
explicit permutation when the same
identities arrive in another order.
Record each source column and destination
row of $A$. On aligned PCM the static
route gives $y[n]=Ax[n]$.

Run one active source at a time. For a
static route, a unit input reveals the
column for that source. Inspect polarity,
gain, timing, and unwanted output. Choose
a distinctive signal when a pure tone
would give ambiguous delay. Check more
than one band when the path includes
filters. A zero column declares a source
exclusion. A zero row declares a silent
destination. A measured zero can also
result from cancellation or silence.
[Channel matrix and clock](../../audio-channel-mapping/references/CHANNEL_MAPPING_CONTRACT.md#exact-matrix-definition) ·
[Signed lag and observation support](../../audio-cross-correlation/SKILL.md)

## Headroom and power

Let $p_j$ bound the magnitude of each
source sample on the stated interval.
For destination $i$, the peak bound for
the declared linear route is
$\sum_j|A_{ij}|p_j$. With unit input bounds
it is the absolute row sum. Keep the
bound and the measured sample peak.
Record the signed peak and its frame.
Use the first frame on a magnitude tie.
Subtract the measured peak magnitude from
the stated ceiling for linear headroom.
Count samples strictly above that ceiling
in magnitude. A sample at the ceiling
has zero headroom.

Measure mean-square power on common
frames. For $N$ aligned frames use the
uncentered second-moment matrix $M$.

$$
M_{jk}=\frac{1}{N}\sum_n x_j[n]x_k[n],
\qquad P_i=A_i M A_i^{\mathsf{T}}.
$$

If using centered covariance, add the
square of the routed mean to the power.
Keep the cross terms for coherent sums
and cancellation. For a fixed matrix,
equal peaks can accompany different mean
square values. Record the mean square of
the rendered samples and the difference
from the analytical prediction.
Use reconstructed peak evidence for a
true-peak delivery limit. Diagnose
clipping at the relevant device or
processing stage.
[Sample peak](../../audio-sample-peak/SKILL.md) ·
[True peak](../../audio-true-peak/SKILL.md) ·
[RMS and crest factor](../../audio-rms-crest-factor/SKILL.md)

## LFE and bass management

Track the labeled LFE source and the
measured subwoofer feed. The feed can
contain contributions from the LFE
channel and filtered main channels.
Record the configured crossover, filter
delay, and gain at each stage.

Run an LFE-only probe and a main-only
probe in the admitted low band. Measure
both the main outputs and the subwoofer
feed. Repeat the main-only probe above
the crossover. Check the contribution
and timing of each path. Use the gain
specified for the playback profile at
the specified stage. Verify the stereo
or mono fold at its own output tap.
Use the programme loudness rule when
measuring a programme with its channel
weights and LFE exclusion.
[BS.775-4, Annex 7 and Attachment 1](https://www.itu.int/dms_pubrec/itu-r/rec/bs/R-REC-BS.775-4-202212-I%21%21PDF-E.pdf) ·
[Programme measurement](../../audio-program-loudness/SKILL.md)

## Output comparison

Identify the route selected for the
measurement. Record any latency, clock,
or unit mapping. Qualify the measured
output on the expected tap and with the
expected ordered identities. Compare
observed minus predicted on their common
valid interval. Use that same interval
for both comparison levels. Keep the
full prediction's interval available.

| Measurement evidence | Comparison |
| --- | --- |
| Output observation is missing | Unobserved |
| Output observation has compatible metadata and disjoint support | No overlap |
| Both captures cover a common interval | Signed residual and levels on that interval |

Keep a measured zero residual on the
frames that support it. Investigate the
channel order, timing, level, filtering,
and nonlinear processing when the
residual exceeds the declared tolerance.
Use measured responses for routes with
frequency-dependent gain or delay.
[Transfer response](../../audio-transfer-response/SKILL.md) ·
[Fixtures](VALIDATION_CASES.md)

## Offline reference

The [reference](../scripts/reference_surround_analysis.py)
uses the pack's labeled matrix and clocked
capture records. Supply a source capture,
the matrix, source and output taps, and
a sample-peak ceiling in the shared PCM
units. The block limit is eight channels
and 256 source frames. The route follows
the mapper's stateless, same-rate PCM
model. A subwoofer example can identify
a discrete output lane as the measured
feed at its tap.

The mapper renders finite binary64
samples. The reference computes the
declared peak bounds and quadratic form
from rational coefficients and represented
input samples. It measures the rendered
PCM and signed residuals on their exact
represented values. Allow for coefficient
and output rounding when comparing the
two powers.

Pass an observed output when its clock,
epoch, exact rate, origin, units, tap,
and ordered layout match the prediction
basis. Preserve measured support when
only part of the block overlaps.
