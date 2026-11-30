# Denoising evaluation validation cases

Let $s=[1,-1,1,-1]$, $v=[1,1,-1,-1]$, and $w=[1,-1,-1,1]$.
Each has energy 4 and mean square 1. The vectors are mutually
orthogonal. Use the noisy input $x=s+v$ and four complete paired
samples for the first table. Keep DC and compare dB values to
within $10^{-8}$ dB.

## Noise reduction and target preservation

| Output | Coherent noise attenuation (dB) | Target gain (dB) | SI-SDR (dB) | Raw target MSE |
| --- | ---: | ---: | ---: | ---: |
| $s+v$ | 0 | 0 | 0 | 1 |
| $s+\tfrac14v$ | 12.041199827 | 0 | 12.041199827 | $\tfrac1{16}$ |
| $\tfrac14s+\tfrac18v$ | 18.061799740 | −12.041199827 | 6.020599913 | $\tfrac{37}{64}$ |
| $\tfrac12s+\tfrac12v$ | 6.020599913 | −6.020599913 | 0 | $\tfrac12$ |

The strongest noise attenuation in the table has a 12.04 dB target
loss. Equal attenuation of both components keeps the baseline SI-SDR.

| Control | Expected evidence |
| --- | --- |
| Added distortion | $y=s+\tfrac14v+\tfrac12w$. The coherent attenuation is 12.041199827 dB. The residual power is $\tfrac14$, raw target MSE is $\tfrac5{16}$, and SI-SDR is 5.051499783 dB. |
| Mute | $y=0$ gives both coefficients zero, raw target MSE 1, coherent attenuation $+\infty$, and unavailable SI-SDR. |
| Polarity | $y=-s+\tfrac14v$ gives target coefficient $-1$, magnitude gain 0 dB, raw target MSE $\tfrac{65}{16}$, and SI-SDR 12.041199827 dB. |
| DC policy | For $y=s+\tfrac14v+1$, mean removal changes SI-SDR to 12.041199827 dB. The raw fit retains residual mean square 1 and noise coefficient $\tfrac14$. |
| Inexact input within tolerance | Use $x=s+\tfrac34v$ with construction MSE tolerance $\tfrac1{16}$. For $y=s+\tfrac14v$ use the observed coefficient ratio of 3. Coherent attenuation is 9.542425094 dB. |

## Correlation and inactive support

Use $v'=s+v$ as the noise contribution, $x=s+v'$, and
$y=s+\tfrac14v'+\tfrac12w$. The normalized determinant is $\tfrac12$.
The joint coefficients are $(1,\tfrac14)$ and residual mean square is
$\tfrac14$. Independent projection ratios against $s$ and $v'$
are $\tfrac54$ and $\tfrac34$. The raw target MSE is $\tfrac38$.
For $v'=s$ the joint fit is unavailable. For $v'=s+v/1024$ the
normalized determinant is $1/1048577$. A declared floor of $1/100$
withholds the fit. The aligned target comparison remains defined.

Use three adjacent windows to test a quiet target and intermittent noise.

| Window | Target and noise | Output | Expected evidence |
| --- | --- | --- | --- |
| Both active | $s,v$ | $s+v/4$ | Joint fit and 12.041199827 dB SI-SDR. |
| Quiet target | $s/16,0$ | $0$ | Observed miss, raw target MSE $1/256$, unavailable SI-SDR. |
| Noise only | $0,v$ | $v/8+w/2$ | Output mean square $17/64$. Total attenuation 5.757310526 dB. Coherent attenuation 18.061799740 dB. |

## Alignment and qualification

With input start $B=2^{60}+67$, use target $[0,1,0,0]$ and noise
$[1,0,0,0]$. Measure the estimate $s+v/4$ for these impulse vectors.
If the output starts at $B+\ell$ for $\ell=-3$ or $+3$, the
correct map gives 4 of 4 paired samples. The map with $\ell-1$
gives 3 of 4 and withholds the full score. Retain separately
measured processor delay under either sign convention for the map.

Using the original orthogonal vectors, remove the second output
sample from $s+v/4$. The paired spans become $[B,B+1)$ and
$[B+2,B+4)$, with no whole-unit score. If that sample is an
observed zero instead, all four samples are paired and raw target
MSE is $\tfrac{19}{64}$.

For $x=s+v+1$, the construction MSE is 1. A tolerance of 0
withholds controlled measurements on that interval even when
the SI-SDR profile removes the mean.

[Regression checks](../../../tests/test_audio_denoising_evaluation_reference.py)
