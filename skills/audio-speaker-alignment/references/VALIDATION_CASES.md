# Speaker alignment fixture values

Use these independent values with the negative-exponent
transform. Start each path at the same reference event.
Use the same transfer units and a qualified sample clock.

## One position and three frequencies

Use 48 kHz. At 50, 100, and 150 Hz set $H_A=1$ and
$H_B=e^{-j2\pi f(0.005)}$. At these bins the latter is
$-j,-1,+j$. This is the transfer of a unit tap at
sample 240. Set both gain multipliers to one.

| Setting | Magnitude at 50 Hz | At 100 Hz | At 150 Hz | Worst power fraction |
| --- | ---: | ---: | ---: | ---: |
| Original polarity and no added delay | $\sqrt{2}$ | 0 | $\sqrt{2}$ | 0 |
| Invert B with no added delay | $\sqrt{2}$ | 2 | $\sqrt{2}$ | 0.5 |
| Delay A by 240 frames with original polarity | 2 | 2 | 2 | 1 |

At 100 Hz the latter two alternatives both give a
power fraction of one. Test both settings over the
three bins. The delay with original polarity wins.
The inverted alternate has complex sum $+2$ at 100 Hz.
The delayed alternate has complex sum $-2$ there.

Verify raw support with a time-domain sum. Use 720
samples at 48 kHz and put unit taps at 0 and 240.
Zero-pad to 960 points. Bin 2 is at 100 Hz. The exact
sum is zero there. Allow $10^{-13}$ of absolute error
for this unit-scale transform check.

## Two positions and a shared delay

At one position make B 192 frames later than A. At
the other make B 288 frames later. Use 48 kHz, unit
gains, original polarity, and the same three bins.

| Added frames on A | Worst magnitude at 100 Hz | Worst magnitude in the band | Worst power fraction |
| --- | ---: | ---: | ---: |
| 192 | 1.618033989 | 1.175570505 | 0.345491503 |
| 240 | 1.902113033 | 1.782013048 | 0.793892626 |
| 288 | 1.618033989 | 1.175570505 | 0.345491503 |

At added delay $d_A$, the squared magnitude at each
position is $2+2\cos(2\pi f(\tau_B-d_A))$.
The 240-frame setting has opposite one-millisecond
residual delays at the two positions. At the
single-position optima the other position limits
the score. Keep that limiting position visible.

## Timing, gain, and support

| Probe | Independent expectation |
| --- | --- |
| Advance the stored B trace by 240 frames in the first fixture. Store all three B values as one. | Restore the advance once. The original 100 Hz cancellation returns before any new control delay. |
| Add 96 frames to both controls in the aligned case. | The magnitudes and power fractions agree. The complex sum rotates by $e^{-j2\pi f(0.002)}$. The largest added delay increases by 96 frames. |
| Use gains `1` and `1/2` with the first fixture. | At 100 Hz the unchanged sum is $+1/2$. With 240 frames of added delay on A, it is $-3/2$. The respective power fractions are $1/9$ and one. |
| On the aligned 100 Hz bin observe `-1.875 + 0j` on the same reference. | The predicted `-2 + 0j` gives observed-minus-predicted residual `+0.125 + 0j`. |
| Remove B's 150 Hz measurement from the second position. | Withhold the shared score for every candidate. Keep the valid sums at both positions. Retain complete predicted cancellation as zero on its valid bin. |
| Use $H_A=2^{500}$, $H_B=-2^{500}$ at 100 Hz. Add $2^{-1100}$ frames to B at 48 kHz. | The signed imaginary sum is approximately $2^{500}\cdot2\pi(100/48000)2^{-1100}$. Check the term against the small-angle expression. |
| Supply differing clock or window evidence for the two branches, or change the reference tap of the combined trace. | Reject the comparison. Calibrate the relationship before adding the responses. |
| At integer origin $n$, use anchor $n+16$ and offsets $[-16,704)$. Shift the observed interval $[n,n+720)$ forward by one frame. | The original interval covers the window exactly. The shifted interval has the same length and misses its first frame. Reject the shifted interval. |

## Activation checks

| Request | Select |
| --- | --- |
| Compare polarity and delay settings for a measured main and sub crossover. | Speaker alignment |
| Recover a room or loudspeaker impulse response from the recorded sweep. | Impulse response |
| Find the coarse lag of two captured waveforms. | Cross-correlation |
| Estimate local delay from phase slope. | Group delay |

[Ven's research fixtures](../../../memory/projects/kisuul/kestrelgaming/handoffs/2026-11-26-audio-speaker-alignment-research-r01.md#executed-checks-and-portable-fixtures) ·
[Gauge's research audit](https://github.com/Kisuul/KestrelGaming/pull/56#pullrequestreview-6072978716)
