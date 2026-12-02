# Loopback latency contract

[Path and timebase](#path-and-timebase) · [Probe and support](#probe-and-support) ·
[Arrival selection](#arrival-selection) · [Trial evidence](#trial-evidence) ·
[Counter trends](#counter-trends) · [Offline reference](#offline-reference)

## Path and timebase

Name the send event and the observed
return. Record the taps, channels,
clock, sample rate, and valid intervals.
Specify the software, electrical,
or acoustic route. Record the stages
included in the measurement, such as
buffering, drivers, converters, signal
processing, propagation, and capture
delivery. Record the stream settings
and the workload.

Use timestamps for the boundaries
they describe. PortAudio identifies
the first ADC sample, the callback
invocation, and the first DAC sample
on its stream timebase. Web Audio's
output timestamp relates context time
to estimated performance time at
output. Check the timebase and the
endpoint for the claim. A block of
$B$ frames has nominal duration
$B/f_s$. Measure the whole route with
its named endpoints. Attribute latency
to individual stages with independent
timing evidence.
[AOSP round-trip method](https://source.android.com/docs/core/audio/latency/measure) ·
[PortAudio callback timing](https://portaudio.com/docs/v19-doxydocs/structPaStreamCallbackTimeInfo.html) ·
[Web Audio output timestamp](https://www.w3.org/TR/webaudio/#dom-audiocontext-getoutputtimestamp)

## Probe and support

Use a waveform with distinctive time
structure. Capture the realized probe.
Allow guard time for the expected
return and competing arrivals. Map
separate clocks to a common timebase
before comparing them. Record delay
from any resampling used for the
mapping. Treat gaps and clock resets
as separate observations.

Let the probe and return start at
frames $s_x$ and $s_y$. Pair $x[n]$
with $y[n+\ell]$. The signed clock
delay is $d=s_y-s_x+\ell$ in samples.
Positive delay means the return is
later. A probe marker at local index
$m$ has send frame $s_x+m$ and
matched return frame $s_y+m+\ell$.
Keep the original frame coordinates.
Use the stated sample rate $f_s$ to
obtain $d/f_s$ seconds.

Declare the inclusive delay range
$[d_{\min},d_{\max}]$. For a reference
of $N_x$ samples, full paired support
requires the return to cover

$$
[\,s_x+d_{\min},\ s_x+d_{\max}+N_x\,).
$$

Use the same full reference interval
for every tested delay. Set a crop's
start to its first retained absolute
frame. Check pair counts as well as
evaluated delay bounds.
[Timebase and epochs](../../audio-timebase-sync/references/TIMEBASE_CONTRACT.md) ·
[Clock and lag](../../audio-cross-correlation/references/CROSS_CORRELATION_CONTRACT.md#clock-and-lag) ·
[Test signals](../../audio-test-signals/SKILL.md)

## Arrival selection

State the polarity rule and gates
before comparing peaks. Use levels
and match quality suited to the
probe and the noise. Inspect the
probe's sidelobes and likely echoes.
Repeat with a changed probe or
geometry when a return is ambiguous.

For a signed product sum $R=\sum xy$
on full support, use $R$ for same
polarity or $|R|$ for unknown
polarity. Retain the original sign.
Use squared cosine as a match gate.

$$
C^2=\frac{R^2}{(\sum x^2)(\sum y^2)}.
$$

Require positive energy in each
paired signal. Apply the product and
match floors on the same support.
On the qualified lag rows, find
local maxima of the chosen score.
Group consecutive equal-score rows
as a flat peak. A gap in qualified
lags ends the group. Keep the lag
span, signed scores, and marker
coordinates for each peak.

Report the earliest qualified peak
and every peak with the strongest
score. Flag peaks at the search
edge or the edge of complete
support. A flat peak carries a
delay interval. Keep its width in
the report.

| Evidence | Result |
| --- | --- |
| A required lag lacks full paired support | Incomplete support. Retain observed peaks as diagnostics. Withhold the full-range selections. |
| Every lag has full support and all returns fail qualification | No qualified arrival. |
| Every lag has full support and at least one peak qualifies | Report the first peak and the strongest group or ties. |

Zero delay is a valid result when
the probe qualifies at that lag.
[Signed scores and peak checks](../../audio-cross-correlation/references/CROSS_CORRELATION_CONTRACT.md#interpret-the-peak) ·
[Path timing and residual](../../audio-impulse-response/references/IMPULSE_RESPONSE_CONTRACT.md#timing-and-residual)

## Trial evidence

Group trials by route, clock epoch,
and operating condition. Keep the
same arrival method for each group.
Report the attempted and qualified
counts, failures, and timeouts.
Give the delay distribution, such as
median and range, for qualified
trials. Report cold-start and steady
results with their own counts.
Keep unresolved peaks with their
evidence.
[Stream buffering](../../audio-stream-buffering/SKILL.md)

## Counter trends

Pair the output and input counters
for each repeated event. Fit

$$
n_{\rm in}=a n_{\rm out}+b
$$

within one stable clock epoch on
each side. Compute the fit from
centered differences. Keep the
residuals in input frames. State
the nominal rate ratio $a_0$ and
report relative slope error as
$10^6(a/a_0-1)$ ppm. Use three or
more pairs to inspect departures
from an affine trend.

The intercept includes the counter
origins and path delay. A changing
queue can also affect the fitted
slope. Use independent anchors,
residuals, and buffering evidence
to attribute a trend. Begin a new
fit after a reset or discontinuity.
[Clock anchors](../../audio-timebase-sync/references/TIMEBASE_CONTRACT.md#external-timestamp-correlation) ·
[Fixture values](VALIDATION_CASES.md)

## Offline reference

The [reference](../scripts/reference_loopback_latency.py)
uses the pack's clocked captures
and linear lag records. Supply the
realized probe, return, path, probe
marker frame, search range, and
arrival rule. The capture limit is
1,024 frames per channel. Use a
guarded crop with enough measured
return for the whole search.

The reference checks full paired
support before returning first and
strongest selections. It ranks
qualified peaks by the signed or
absolute product sum. Comparisons,
lag times, and counter fits retain
exact arithmetic.

For the trend check, supply two to
1,024 chronological counter pairs
on declared nominal rates. Both
counters advance within a stable
epoch. Report the slope, intercept,
and residuals with the pairs.
