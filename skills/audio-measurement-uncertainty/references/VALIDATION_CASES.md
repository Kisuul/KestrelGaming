# Audio measurement uncertainty validation cases

Use exact decimal inputs for the variance checks. The dB
uncertainty values below are rounded for display. For
standard and expanded values, compare to those displayed
values within $10^{-11}$ dB.

## Paired levels

Let $L_A=84+c_A+e_A$ and $L_B=80+c_B+e_B$, in dB with the
same reference. The calibration terms each have standard
uncertainty 0.6 dB, and the independent repeat terms have
standard uncertainties 0.2 and 0.3 dB. The sensitivity row
for the 4 dB difference is $(1,-1)$. The level variances are
0.40 and 0.45 dB².

| Calibration relationship | Covariance (dB²) | Variance of difference (dB²) | $u_c$ (dB) |
| --- | ---: | ---: | ---: |
| Fully shared | 0.36 | 0.13 | 0.360555127546 |
| Correlation $+0.5$ | 0.18 | 0.49 | 0.700000000000 |
| Independent | 0 | 0.85 | 0.921954445729 |
| Correlation $-0.5$, synthetic sign control | −0.18 | 1.21 | 1.100000000000 |

For the fully shared case, $k=2$ gives expanded uncertainty
0.721110255093 dB. With the same covariance and sensitivity
$(1,1)$, the variance is 1.57 dB². If the matrix contains only
the shared calibration term, all entries are 0.36 dB².
The matrix is singular and valid, and the difference has
exactly zero variance.

## Repeat readings

Use a declared arithmetic mean in dB. In sixteen absolute
readings, set the common calibration standard uncertainty to
0.6 dB and the independent uncertainty of each reading to
0.4 dB. The mean variance is 0.37 dB² and $u_c$ is
0.608276253030 dB. If the common term is wrongly treated
as independent in every reading, the result becomes
0.0325 dB² with $u_c$ of 0.180277563773 dB.

For each mean in the two-level case, take sixteen independent
repeats per side with standard uncertainties 0.2 and 0.3 dB
per reading, respectively. Keep one calibration term per
side. The repeat contribution to the difference variance is
$(0.2^2+0.3^2)/16$.

| Calibration relationship between the two means | Variance (dB²) | $u_c$ (dB) |
| --- | ---: | ---: |
| Fully shared | $13/1600$ | 0.090138781887 |
| Correlation $+0.5$ | $589/1600$ | 0.606733054976 |
| Independent calibration across sides | $1165/1600$ | 0.853302408294 |

## Covariance qualification

| Control | Expected result |
| --- | --- |
| Unit diagonal with $C_{12}=C_{13}=0.9$, $C_{23}=-0.9$, and symmetric entries | Reject the full matrix. All two-input marginals pass. The witness $z=(-1,1,1)$ gives $z^{\mathsf T}Cz=-2.4$. |
| Zero-variance input with a nonzero coupling | Reject. A zero-variance input with all zero couplings is valid. |
| Asymmetric entries | Reject, including a missing entry with a known value in the mirrored position. |
| Both mirrored entries missing | Retain the missing pair and leave uncertainty unavailable. An explicitly supplied zero pair permits propagation if the completed matrix is valid. |
| Exact cancellation and tiny positive variance | Return zero for exact cancellation. Report a range error if a positive root would round to zero. |

## Pinned simulation cross-check

Use a fresh NumPy 2.3.5 generator with PCG64 seed `690069`.
Draw one `(3, 500000)` array of standard normal `float64`
values. Scale its rows in order by 0.6, 0.2, and 0.3 to
obtain $c,e_A,e_B$. Pair both levels by column with the same
$c$. The sample standard deviation of
$(84+c+e_A)-(80+c+e_B)$, with the $N-1$ denominator, is
0.360005873278414 dB. The exact budget gives
0.360555127546 dB. Keep the seed, shape, row mapping, and
denominator for an exact replay.
[Research fixture and replay conventions](../../../memory/projects/kisuul/kestrelgaming/handoffs/2026-11-26-audio-measurement-uncertainty-research-r01.md)

[Regression checks](../../../tests/test_audio_measurement_uncertainty.py)
