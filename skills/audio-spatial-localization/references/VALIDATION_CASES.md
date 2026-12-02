# Spatial localization fixture values

Use 48 kHz and $c=343$ m/s. Start sample
indices at zero unless the fixture says
otherwise. Positive lag means the second
receiver is later.

## One pair and an arrival direction

Put receivers at $(0,0)$ and $(0.20,0)$ m.
For a source 30° from $+y$ toward $+x$,
the projection is −13.994169096 samples.
Put `[1,-1,1,1,-1,-1,1]` at indices 55
and 41 in otherwise zero 128-sample
channels. The linear correlation peaks at
−14. Within the front half-plane that
delay gives approximately 30.013784°.
The rear direction at 149.986216° shares
the projection. Keep both on a grid that
contains both, with a fit tolerance of
half a sample.

| Pair probe | Expected result |
| --- | --- |
| Add four samples of measured latency to the second channel. | The observed peak moves to −10. Subtract four to recover −14. With a half-sample margin the raw range is `[-24,32]`. |
| Swap that calibrated pair. | The observed and corrected peaks are +10 and +14. The raw range is `[-32,24]`. |
| Use the original pair with zero, then half a sample of search margin. | The nominal bound is ±27.988338192 samples. The integer ranges are `[-27,27]` and `[-28,28]`. A measured +28 fits the margin. Without calibration +29 exceeds the expanded range. |
| Add a calibration difference of +3/4 sample with a half-sample margin. | The raw integer range is `[-27,29]`. With an observed lag of +28 the corrected lag is +27.25. |
| Use a pair with spacing $343/2000$ m and zero margin. | The inclusive search is `[-24,24]`. An arbitrarily smaller spacing gives `[-23,23]`. |
| Use a half-sample interval about 0, then about −27. | The bearing intervals are approximately −1.024° to +1.024° and 71.231° to 79.281° on the front half-plane. |

## Mirror locations and closure

Place the receivers at $(-0.3,0)$,
$(0.3,0)$, and $(0,0.15)$ m. Evaluate
source positions $(0,+0.4)$ and $(0,-0.4)$ m.

| Candidate | Distances to the three receivers | Modeled $i\to j$ delay | Modeled $i\to k$ delay |
| --- | --- | ---: | ---: |
| Upper | $0.50,\ 0.50,\ 0.25$ m | 0 samples | −34.985423 samples |
| Lower | $0.50,\ 0.50,\ 0.55$ m | 0 samples | +6.997085 samples |

Use an observed lag of zero for $i\to j$.
Both candidates pass this pair. Add an
observed −35 samples on $i\to k$ with
half a sample of fit tolerance. The upper
position passes both pairs.

At the upper position use measured lags
$(q_{ij},q_{jk},q_{ik})=(0,-35,-35)$ in
samples. Closure is zero. Replace $q_{ik}$
with −31 and obtain −4 samples. All three
altered lags fit their separate physical
bounds.

## Ambiguity and data support

Repeat a 12-sample period of a 4 kHz
cosine. Advance the measurement by 14
samples. In two 128-sample records, use
reference indices $[32,92)$ and retain
the full measurement. With the 0.20 m
pair and half-sample search margin, the
lags `[-26,-14,-2,10,22]` all give unit
cosine scores across the same 60 reference
samples.

| Probe | Expected result |
| --- | --- |
| Remove the third channel in the mirror fixture while requiring $i\to k$. | Report insufficient pair evidence. Keep the valid zero lag and the diagnostics from $i\to j$. |
| Restore the third channel and test only the lower position with the upper source observation. | Report no supported candidate on the supplied grid. |
| Change the epoch of one channel's capture. | The pair correlation requires a shared clock and epoch before comparing these captures. |
| Place the source far above the first receiver in the 0.20 m pair. Require a zero modeled delay with zero tolerance. | The second path is longer by a small positive distance. Keep it distinct from exact zero. |

[Ven's research fixtures](../../../memory/projects/kisuul/kestrelgaming/handoffs/2026-11-26-audio-spatial-localization-research-r01.md#executed-checks-and-portable-fixtures) ·
[Gauge's research audit](https://github.com/Kisuul/KestrelGaming/pull/56#pullrequestreview-6072978716)
