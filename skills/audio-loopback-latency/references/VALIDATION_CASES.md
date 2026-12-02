# Loopback latency fixture values

## Two returns on the sample clock

Use 48 kHz. Let the reference start
at $s_x=2^{60}+37$. Put the probe
`[1,-1,1,1,-1,-1,-1,1]` at local
index 40 in a 128-sample reference.
Start the 1,500-sample return at
$s_y=s_x+120$. Put copies at
indices 1,107 and 1,240 with gains
0.25 and 0.8. Set all other
samples to zero.

For the bounded reference, use
return indices $[1000,1400)$ and
start the crop at $s_y+1000$.
Search clock delays $[1160,1340]$.
Require the full 128 pairs,
product sum at least 1, and squared
cosine at least $3/4$ on the
stated polarity rule.

| Return | Original local lag | Cropped local lag | Clock delay | Product sum |
| --- | ---: | ---: | ---: | ---: |
| Early | 1,067 | 67 | 1,187 samples | 2 |
| Late | 1,200 | 200 | 1,320 samples | about 6.4 |

The absolute probe marker is
$s_x+40$. The return markers are
$s_x+1227$ and $s_x+1360$.
The first delay is approximately
24.729167 ms. The strongest is
27.500000 ms.

For a separate full-curve check,
use linear FFT correlation with
length at least 1,627. Read lags
modulo that length. Compare every
feasible lag with the direct sum.
An absolute tolerance of $10^{-13}$
product-sum units covers the
unit-scale fixture replay.

## Qualification and coverage

| Probe | Expected result |
| --- | --- |
| Invert the early copy. Use the positive rule and then the absolute rule. | The positive rule keeps only 1,320. The absolute rule also keeps 1,187 with signed product sum −2. |
| Use equal gains of 0.25 on both copies. | Both delays tie for the strongest peak. |
| Change the return crop to $[1080,1400)$ with its correct absolute start. | The raw evaluated range still includes all requested lags. Full support starts at 1,200. The late peak remains a diagnostic. The full-range first and strongest selections are unavailable. |
| Use a silent return and complete coverage. Then align a qualified copy at zero lag. | The silent case has no qualified arrival. The aligned copy measures zero delay. |
| Change the return's clock, rate, or epoch. | Establish a common basis before comparison. |

For a flat-peak check, use reference
`[1,1]` and return
`[0,1,1,1,0,-1,-1,0,0]` on the
same start. Search $[0,7]$. Use
absolute product at least 1 and
squared cosine at least $1/2$.
Keep the flat span $[1,2]$ and
the inverted peak at 5. Both
have strength 2.

## Counter trends

Use nominal 48 kHz on both sides.
Pair sends `[0,240000,480000]`
with returns `[720,240732,480744]`.
The fitted slope is $20001/20000$,
or +50 ppm relative to one.
The intercept is 720 input frames.
The nominal counter difference
changes by 24 frames, or 0.5 ms
at 48 kHz.

Increase the middle return by
three frames. Expect slope
$20001/20000$, intercept 721,
and residuals $(-1,2,-1)$ in
input frames. In a separate
test, add large fixed offsets
to both counters. Retain the
slope and residuals. If the
offsets are $c_x,c_y$, the
intercept changes by $c_y-a c_x$.

[Ven's research fixtures](../../../memory/projects/kisuul/kestrelgaming/handoffs/2026-11-26-audio-loopback-latency-research-r01.md#executed-checks-and-portable-fixtures) ·
[Gauge's research audit](https://github.com/Kisuul/KestrelGaming/pull/56#pullrequestreview-6072978716)
