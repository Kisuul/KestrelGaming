# SPL metering contract

[Pressure calibration](#pressure-calibration) ·
[Frequency weighting](#frequency-weighting) ·
[Equivalent continuous level](#equivalent-continuous-level) ·
[Time weighting and maxima](#time-weighting-and-maxima) ·
[Reference operation](#reference-operation)

## Pressure calibration

Record the microphone, incidence or coupler condition,
preamp gain, ADC scale, calibrated tap, channel IDs, sample
clock, rate, epoch, and calibration identity. Use
$p_0=20\,\mu\mathrm{Pa}$ for airborne sound pressure.
For a declared calibrator level $L_c$ and a settled measured
RMS $x_c$ in input units, use

$$
p_c=p_0 10^{L_c/20},\qquad g=p_c/x_c,\qquad p[n]=g x[n].
$$

Use the documented effective calibrator level, frequency,
corrections, and gain settings. A calibration stated as
94.000 dB gives about 1.002374467 Pa RMS. One pascal RMS
is about 93.979400 dB. Preserve the distinction between
RMS and peak. When pressure calibration is unavailable,
report the digital level with its declared digital reference.
[B&K level definitions](https://www.bksv.com/downloads/2245/instruction%20manual/be1910.pdf) ·
[IEC 60942 sound calibrators](https://webstore.iec.ch/en/publication/30045) ·
[PCM scale and valid bits](../../audio-sample-formats/references/PCM_FORMAT_CONTRACT.md)

## Frequency weighting

Use frequency-weighted pressure $p_W[n]$ for all three
level quantities. Apply the filter before the square.
A and C have different response goals. The digital Z
reference uses identity. Record design, rate, revision,
initial conditions, and tested response band. A 1 kHz
tone verifies one point. Verify the rest of the required
band with a frequency sweep or independent response check.
[Filter design and state](../../audio-filter-design/references/FILTER_DESIGN_CONTRACT.md) ·
[IEC 61672-1 Table 3 and Annex E](https://citationregulator.vofoxsolutions.com/iec/111)

The experimental bilinear A and C profiles normalize at
1 kHz and use the accepted causal SOS filter. The 48 kHz
fixtures check 257 frequencies from 20 Hz to 4 kHz and
compare additional literal frequencies above that band.
At 16 kHz the digital response is about 6.4 dB below
its analog target. Use the same exact frequency when
comparing an analog target and a digital response. The
standard's nominal labels represent preferred centers.
Use independently qualified coefficients for the intended
band.
[IEC 61672-1 instrument scope](https://webstore.iec.ch/en/publication/5708) ·
[Weighting fixtures](../../../tests/fixtures/AUDIO_SPL_METERING_GOLDENS.md#frequency-weighting)

## Equivalent continuous level

Use exact half-open intervals and duration $T=N/F_s$.
The integral of squared pressure, $E_W$, is in
$\mathrm{Pa}^2\,\mathrm{s}$. Under the discrete sample model,
for $N>0$ valid samples use

$$
E_W=\frac{1}{F_s}\sum_n p_W[n]^2,\qquad
P_W=E_W/T,\qquad
L_{W,\mathrm{eq},T}=10\log_{10}(P_W/p_0^2).
$$

Pool compatible disjoint observations by adding exposures
and observed durations. Keep the requested interval, observed
duration, and missing spans. A complete interval gives Leq.
A partial interval gives an observed level with its actual
duration. A gap or overload gives unavailable coverage for
the affected frames. An observed all-zero interval gives
zero pressure power and minus infinity dB. Apply display
floors after computing the result.
[Timebase and epochs](../../audio-timebase-sync/references/TIMEBASE_CONTRACT.md) ·
[Missing and replacement audio](../../audio-dropout-detection/SKILL.md)

## Time weighting and maxima

For the held squared-pressure model, use a state $q$ with

$$
q[n]=q[n-1]+\beta\bigl(p_W[n]^2-q[n-1]\bigr),\qquad
\beta=-\operatorname{expm1}\bigl(-1/(F_s\tau)\bigr).
$$

Fast uses $\tau=0.125$ s. Slow uses $\tau=1$ s.
Convert the state to $10\log_{10}(q/p_0^2)$. Treat the two
states as independent. The reference stores the square root
of each state in binary64 and updates the equivalent
weighted energy. Keep filter and detector histories across
contiguous callbacks. Record the initial conditions and
warm-up separately from the requested integration window.
[Envelope state convention](../../audio-envelope-dynamics/references/ENVELOPE_DYNAMICS_CONTRACT.md) ·
[NTi Fast maximum and Leq](https://www.nti-audio.com/en/support/know-how/what-are-laeq-and-lafmax)

The binary64 detector has a numerical floor. A sufficiently
small nonzero weighted pressure can produce a zero RMS
state and minus infinity dB. Check the weighted samples or
linear exposure to establish measured silence.
[Fast and Slow fixtures](../../../tests/fixtures/AUDIO_SPL_METERING_GOLDENS.md#fast-and-slow)

The state after sample $n$ is ready at exclusive frontier
$n+1$. Find the greatest state over the requested interval
at sample resolution. Keep the earliest frontier for equal
maxima. The reference reports an interval-wide Fast or Slow
maximum when all frames belong to one continuous epoch.
Keep individual block maxima when coverage or history changes.
A captured sample peak uses the largest absolute weighted
pressure sample, its signed value, and its sample index.
Label it as a sample-based peak estimate.
[B&K time-weighted and peak quantities](https://www.bksv.com/downloads/2245/instruction%20manual/be1910.pdf)

## Reference operation

Use `calibration_gain` for the declared calibrator level and
digital RMS. Supply calibrated planar Pa to `SPLStream`
with a `ScopeEpoch`, calibration ID and `WeightingProfile`.
Use identity Z or a sample-rate-specific A or C filter.
The example `bilinear_weighting` supplies the experimental
profile above. Each ingest accepts one to 256 frames and
one to eight channels. It returns the linear sum, final
detector states, maxima, and sample peak per channel.

Keep the host's overload and coverage evidence. A flagged
overload, invalid sample, gap, or overlap leaves the accepted
state intact. Declare a fresh epoch after a discontinuity.
An epoch starts with zero filter and time-weighting history.
Process warm-up before the query and split blocks at its
boundaries. Call `summarize_spl` with whole disjoint blocks
and a channel ID. It uses a single verified sample grid.
It pools compatible energy across epochs and reports coverage.
Confirm the clock mapping before grouping epoch results.

Use the [reference script](../scripts/reference_spl_metering.py)
with the accepted dropout, envelope, filter, oscilloscope,
level, and timebase script directories on the import path.
Use test evidence for frequency response, linearity, noise
floor, overload, and the complete instrument before making
a class claim.
