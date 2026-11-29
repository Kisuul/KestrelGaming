# Room acoustics measurement contract

## Position and observation

Record the room condition, source and receiver
positions, orientations, gain and level. Use one
source and receiver pair per result. Keep the band
edges, filter, tap, observed span, and capture
clock. In a small room, inspect local decay by band
and position. Check the effect of room modes before
pooling positions. [REW room decay guidance](https://www.roomeqwizard.com/help/help/html/graph_rt60.html)

Choose the direct arrival on the original sample
grid. Record the evidence for that arrival. Account
for band-filter timing, including delay and ringing.
Retain any timing correction with the capture. Check
that the excitation covers the band used for the
analysis.
[Impulse response timing](../../audio-impulse-response/references/IMPULSE_RESPONSE_CONTRACT.md#timing-and-residual) ·
[Sample clock](../../audio-timebase-sync/SKILL.md)

## Tail and noise

Use an observed, contiguous interval from the
arrival $n_0$ to the exclusive integration end $u$.
Declare a usable decay end at or before $u$.
Support these times with observed tail coverage,
a band noise estimate, or repeat measurements.
An integration endpoint can force a steep drop
in the reverse sum. Compare the result at a
second defensible end when the tail is uncertain.
[Schroeder, 1965](https://doi.org/10.1121/1.1909343) ·
[Xiang on integration limits and noise](https://doi.org/10.1121/10.0035562)

In the bounded reference, use the uncorrected sum
over the declared interval. If supplied, use band
noise power $p$ from a separate noise observation
in the same units. Its expected energy over
$n_f$ samples is $B=p n_f$. For a declared minimum
signal-to-noise power ratio $q$, require
$E\ge(1+q)B$. A 10 dB margin uses $q=10$.
Apply this guard to each fitted and bracketing
sample. Use the number of included tail frames at
each sample. When evaluating a split, use the
frame count and energy of each side.

The guard assumes stationary additive noise and
an applicable mean-square estimate. Keep the
noise evidence with the result. The guard tests
energy support. Keep the integration-end and
noise uncertainty visible when reporting the
measurement.

## Decay fits

For the supplied band-filtered samples, compute

$$
E[n]=\sum_{k=n}^{u-1} h_b[k]^2,\qquad
D[n]=10\log_{10}\left(\frac{E[n]}{E[n_0]}\right).
$$

Evaluate the level for positive energy. Use
elapsed seconds from the arrival for the fit.
Set the level range before fitting.

| Metric | Inclusive range in dB |
| --- | --- |
| EDT | 0 to -10 |
| T20 | -5 to -25 |
| T30 | -5 to -35 |

Fit the samples within the range with equal
weights. Require both bounds to occur at or
between observed positive-energy levels. Use
at least three distinct sample times. For a
negative slope $m$ in dB/s, the estimate is
$-60/m$ seconds.
[Decay ranges](https://www.roomeqwizard.com/help/help/html/graph_rt60.html)

Record each selected interval, its actual levels,
point count, slope, and RMS residual in dB. Check
the residual and the slope across ranges for
curvature. The reference reports a qualified
estimate when the tail, usable decay end, and
optional noise gate all qualify the fit. It can
retain a raw diagnostic fit when one of those
gates fails. Withhold the estimate when the
range is unobserved, the points are insufficient,
or the slope fails to decay.

## Energy splits

Set $t_c$ to 50 ms for C50 and D50. Use 80 ms
for C80. The first late sample is
$n_0+\lceil f_s t_c\rceil$. Keep the rate as a
rational number and the sample positions as
integers. Use the samples strictly before the
cutoff for early energy and the remaining
observed samples before $u$ for late energy.

For positive energies on both sides, clarity
is $10\log_{10}(E_\mathrm{early}/E_\mathrm{late})$.
D50 is $E_\mathrm{early}/(E_\mathrm{early}+E_\mathrm{late})$.
Label the fraction or percent. Require qualified
tail coverage and at least one observed late
sample. Label zero energy for either side or for
the whole response. When one side is zero and
the tail evidence qualifies, the early fraction
is exactly zero or one. The finite clarity field
is unavailable in that state.
[Clarity and definition](https://www.roomeqwizard.com/help/help/html/graph_rt60.html)

## Offline reference

Supply one source setup, receiver setup, room
condition, and filter label. Link these labels
to the measurement records with positions,
orientations, and levels. Give the band edges
and select one captured channel. Supply the
arrival and tail evidence independently of
the fit.

The reference accepts consecutive `CaptureWindow`
blocks from one epoch. It accepts up to 1,048,576
integrated frames. Each block retains its sample
rate, units, and tap. Set the integration interval
within the observed support. The reference rejects
a gap, overlap, or a changed epoch. Filter the
response upstream. Check that the stated band fits
the sample rate.
[Shared capture window](../../audio-oscilloscope/SKILL.md)

The reference sums the represented squared samples
as exact integers on a common dyadic grid. It
uses the unrounded energy ratios to test dB
boundary membership. The displayed dB levels
and least-squares residual use binary64. Sample
positions and energy fractions stay exact.
The result includes the observed span and profile.
Interpret the early fraction at 50 ms as D50.

[Optional reference calculation](../scripts/reference_room_acoustics.py) ·
[Portable fixture values](VALIDATION_CASES.md)

ISO 3382-1:2009 covers performance spaces.
ISO 3382-2:2008 covers reverberation time in
ordinary rooms. A conformance claim needs the
applicable procedure, apparatus, measurement
positions, and test report.
[ISO 3382-1:2009](https://www.iso.org/standard/40979.html) ·
[ISO 3382-2:2008](https://www.iso.org/standard/36201.html)
