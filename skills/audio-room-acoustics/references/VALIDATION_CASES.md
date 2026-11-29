# Room acoustics fixture values

Use these expectations to check the analysis of an
already band-filtered response. Use 1,000 samples/s
for the decay fixtures. Set $t=n/1000$. Supply the
square root of each listed squared sample as the
input sample. Use equal weights for the fits and
inclusive level bounds.

## Decay fits

| Squared samples | EDT (s) | T20 (s) | T30 (s) | Qualification |
| --- | ---: | ---: | ---: | --- |
| $10^{-6t/0.60}$, 2,400 samples | 0.600000 | 0.600000 | 0.600000 | Use the known complete tail. |
| $10^{-6t/0.30}+0.04\cdot10^{-6t/0.90}$, 2,400 samples | 0.355469 | 0.634134 | 0.764818 | Keep the earlier and later slopes visible. |
| $10^{-6t/0.60}+0.0001$, 2,400 samples | 0.611572 | 4.682822 | 9.125637 | At a mean-square noise floor of `0.0001` and signal-to-noise power ratio of `10`, report EDT. Withhold T20 and T30. |
| $10^{-6t/0.60}$, 220 samples | 0.586819 | 0.493411 | 0.444087 | The curve reaches below -35 dB. Withhold the estimates when the physical tail is known to be incomplete. |

Compare the raw synthetic fit values to within
$10^{-6}$ s for the rounded values in this table.
For each exponential component, obtain the finite
tail sum from $Aq^n(1-q^{N-n})/(1-q)$ with
$q=10^{-6/(f_sT)}$. Add the floor term $p(N-n)$
before normalizing in the noise fixture. The raw
fits describe the selected portion of the curve.
The tail and noise evidence determines qualification.

Use a separate usable decay end at offset 205 on
the complete 0.600 s record. Retain the complete
geometric sum for the curve. EDT stays qualified.
T20 and T30 retain their raw diagnostic fits and
lack usable range. Fit bounds need observed
positive energy on both sides or a sample at the
exact bound.

For a small boundary case, use samples `[3, 0, 1]`.
The backwards energies are `[10, 1, 1]`. EDT uses
all three levels `[0, -10, -10]` and gives `0.012 s`.
Use `[3, 1]` to check refusal when only two distinct
times are available. Use `[20, 0, 0, 0, 3, 1]` to
check the zero slope of the T20 plateau.

## Early and late energy

Use an arrival index $2^{60}+51$. Shift the samples
and the arrival together and repeat the calculation.

| Sample rate and taps after arrival | Cutoff | Expected result |
| --- | --- | --- |
| 1,000 samples/s. Put `1`, `-1/2`, and `1/2` at offsets 0, 79, and 80. | 80 ms | Offset 80 is late. Early energy `5/4`, late energy `1/4`, C80 `6.989700043 dB`. |
| 11,025 samples/s. Put the same values at offsets 0, 551, and 552. | 50 ms | The cutoff is at 551.25 frames. Offset 552 is first late. C50 `6.989700043 dB`, D50 `5/6`. |
| 1,000 samples/s. End the supplied interval at the exclusive offset 80. | 80 ms | Late support is unavailable and there is no C80 result. |
| 1,000 samples/s. Observe both sides of the cutoff with the only tap at zero or exactly at the cutoff. | 80 ms | A zero-energy side has a named state. The early fraction is one or zero. The finite clarity field is unavailable. |
| Multiply both halves of the first fixture by $2^{600}$ or $2^{-600}$. | 80 ms | The absolute squared sums change. The energy ratios and clarity agree with the original. |

With all samples zero, report zero total energy.
Retain explicit early and late energy values when
both intervals are present. Reject a gap, overlap,
or change of capture epoch across submitted
windows. Preserve the room, source, receiver,
filter, and sample clock identities.

## Activation checks

| Request | Select |
| --- | --- |
| Measure decay and clarity from a calibrated room impulse response. | Room acoustics |
| Determine whether a noisy room tail supports T30. | Room acoustics |
| Recover the impulse response from the stimulus and recording. | Impulse response |
| Select a broadband measurement stimulus and its guard lengths. | Audio test signals |
| Measure sound pressure over a specified time interval. | SPL metering |

[Ven's research fixtures](../../../memory/projects/kisuul/kestrelgaming/handoffs/2026-11-26-audio-room-acoustics-research-r01.md#executed-checks-and-portable-fixtures) ·
[Gauge's research audit](https://github.com/Kisuul/KestrelGaming/pull/56#pullrequestreview-6072978716)
