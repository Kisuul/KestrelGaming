# Impulse response fixture values

Use the values below as independent expectations.
Derive the recordings by linear convolution or use the
listed samples. Compare the sample indices and bin
states exactly. Use a maximum absolute error of
`1e-12` for the small, unit-scale transform fixtures.

## Linear support and timing

Use 48 kHz and put the excitation at sample
`9007199254741003`. Use `[1, 1/4, -1/8, 1/16]`
for the excitation. Use a 42-sample impulse
response. Put `+1/4` at offset 19 and `-1/2` at
offset 41. All other taps are zero.

| Output index | 19 | 20 | 21 | 22 | 41 | 42 | 43 | 44 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Output sample | 1/4 | 1/16 | -1/32 | 1/64 | -1/2 | -1/8 | 1/16 | -1/32 |

The complete output has 45 samples. On a 64-point
grid the true response is
$H[k]=\tfrac14e^{-j2\pi19k/64}-\tfrac12e^{-j2\pi41k/64}$.
In particular, DC is `-1/4`, bin 16 is `+3j/4`, and
Nyquist is `+1/4`. At threshold `1/8`, the first
arrival is at 19 and the strongest is at 41.
The linear residual is zero in exact arithmetic.

- Fold the complete output modulo 32 in a separate
  control calculation. The late tap comes back at 9.
  The measurement must reject a length of 32 for
  the declared linear support.
- Remove sample 44. Its value is `-1/32`. Report an
  incomplete observation, even when the transform
  grid has 64 positions.
- Add measured guard frames around the model interval.
  Keep those frames in the original recording. Use
  the same 45 samples for the model residual.
- Move both taps seven samples later in the observed
  response and increase the declared response length
  to 49. Supply a measured acquisition offset of
  `+7` frames. The observed delay pair is `(26, 48)`.
  The corrected pair is `(19, 41)`. Preserve the raw
  sample indices and report `19/48000` and `41/48000`
  seconds.
- Use a unit impulse and response `[0, -1/4, 1/2]`.
  At threshold `1/4`, sample 1 qualifies with signed
  amplitude `-1/4`. Sample 2 is the strongest. With
  response `[0, -1/2, 1/2]`, the equal maxima use the
  earlier index.

## Excitation and residuals

| Probe | Independent expectation |
| --- | --- |
| Use excitation `[1, -1]`, response `[1/2, -1/4, -1/4]`, a 16-point grid and zero regularization. | DC is unexcited. The known two-tap model has DC gain `3/4`. Set the inverse's DC coefficient to zero. Its grid starts with `29/64, 13/64` and all other values are `-3/64`. The cropped two-tap estimate gives measured-minus-predicted residual `[3/64, 0, -3/64]`. |
| Use the same null case with $\lambda=1/1000$. | DC remains unexcited. At Nyquist, $X=2$ and $Y=1/2$. The estimate is `1000/4001`. |
| Use `[2]` as the excitation and `[-1]` as the output. Set the power floor to `4`. | The bin qualifies at equality. A floor above `4` rejects it. Direct gain is `-1/2`. With $\lambda=4$ and a transform the regularized gain is `-1/4`. Multiplying both observed traces by four and $\lambda$ by sixteen preserves that gain. |
| Use excitation `[1, 1, 1]`, response `[1/2, 1/2, 1/2]`, a six-point grid, and zero requested floor. | Bin 2 has a mathematical excitation null. At represented roots, a tiny nonzero result also withholds the bin. |
| Use excitation `[1, 1]` and response `[0, 0]` on a two-point grid. | DC has sufficient excitation and zero transfer. Even Nyquist is unexcited. The reported response samples are zero. |
| On a five-point grid use excitation `[1]`, response `[0, 1/4, -1/2]`, and three response taps. | The last nonnegative bin has a conjugate partner. The inverse recovers the three taps. For a four-point transform, the even Nyquist bin has no partner. |
| Divide the largest finite binary64 sample by the smallest positive one, then reverse the inputs. Use one-sample captures. | The exact gain is finite in both cases. A represented rational has both the large gain and its reciprocal. The prediction residual is zero. |

For the unexcited DC case the periodic grid predicts
the periodic recording exactly. The subtracted constant
cancels under circular convolution with `[1, -1]`.
A finite two-tap model can infer DC from the first two
observations. That inference requires the support
assumption.

## Routing checks

| Request | Select |
| --- | --- |
| Recover the impulse response from a played sweep and a recorded result. | Impulse response |
| Check which arrival is first when a later reflection is stronger. | Impulse response |
| Generate a sweep with known phase and guards. | Audio test signals |
| Estimate H1 or H2 with paired Welch averages. | Transfer response |
| Estimate group delay from a sampled phase slope. | Group delay |

[Ven's research fixtures](../../../memory/projects/kisuul/kestrelgaming/handoffs/2026-11-26-audio-impulse-response-research-r01.md#executed-checks-and-portable-fixtures) ·
[Gauge's research audit](https://github.com/Kisuul/KestrelGaming/pull/56#pullrequestreview-6072978716)
