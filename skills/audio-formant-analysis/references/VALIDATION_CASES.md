# Formant analysis validation cases

## Known poles and rate

Use a rate of 16,000 Hz. For each row, compute
$r=\exp(-\pi B/f_s)$ and $\theta=2\pi f/f_s$.
Use roots $r e^{\pm j\theta}$. Build $P$ by multiplying
all six factors. An equivalent real quadratic factor
is $z^2-2r\cos(\theta)z+r^2$.

| Frequency (Hz) | Damping bandwidth (Hz) |
| ---: | ---: |
| 550 | 75 |
| 1,550 | 110 |
| 2,600 | 150 |

Use a 4,000 Hz ceiling, frequency interval
$[100,4000]$ Hz, bandwidth interval $[1,1000]$ Hz,
and root tolerance $10^{-8}$. Solve the polynomial
and check three upper-root candidates. With binary64
inputs and a well-resolved solution, absolute errors
are below $10^{-6}$ Hz.

Reuse the coefficients and roots at a fit rate of
8,000 Hz. Keep the same candidate intervals.
Expect $(275,37.5)$, $(775,55)$, and $(1300,75)$ Hz.
An input rate of 48,000 Hz in the frame record
has no effect on this conversion. Keep the physical
resampling stage when assessing a real frame.

## Root verification

| Probe | Expected result |
| --- | --- |
| Replace all six roots with three copies of the first conjugate pair. | Individual residuals can pass. The full reconstruction fails and withholds candidates. |
| Drop the final root. | Count verification fails. Keep the remaining diagnostics. |
| Supply an extra upper root in place of a lower root. | The conjugacy check fails. |
| Use $P(z)=z^2+r^2$ with $r=0.9999999$. Allow bandwidths down to zero. | The candidate is at 4,000 Hz with positive damping bandwidth near $0.000509296$ Hz. |
| Use $P(z)=z^2+1$ and supply roots $\pm j$. | The model is marginal and supplies no qualified candidate. |
| Use the same polynomial with supplied roots $\pm0.999999999j$ and tolerance $10^{-8}$. | The approximate roots pass residual and coefficient tolerance. The coefficient stability check withholds the estimate. |
| Use $P(z)=z^2+(1.01)^2$. | The model is unstable. Preserve the supplied radii. |
| Use $P(z)=z(z-1/2)$. | Keep two root diagnostics and empty candidates. |

## Fit and excitation

- Fit an unwindowed order-six model to the known
  model's response to 50,000 standard normal samples.
  Start the filter at rest. For the recorded replay,
  use NumPy 2.3.5 with PCG64 seed 610061.
  Drop the first 2,048 outputs. Use least squares
  with six delayed columns and no intercept.
  The replay gives $(550.872,73.343)$,
  $(1549.834,109.943)$, and $(2597.409,152.792)$ Hz
  to the shown precision. This checks a simulated
  fit with known excitation and coefficients.
- Fit order four to 2,048 samples of
  $\cos(2\pi n/40)+0.3\cos(2\pi n/20)$
  at 16 kHz. Use the same least-squares
  rule. Expect angles near 400 and 800 Hz
  and radii within $10^{-10}$ of unity.
  Treat these lines as evidence of the two tones.
  Withhold the formant label. Keep the fitted root
  angles, radii, and excitation status in the trace.
- Attempt an order-six fit on 11 samples and on
  12 constant samples. The first case has five
  predictor rows. The second has six rows and
  rank one. Both fail the support or rank check for
  a unique unregularized least-squares fit.
- Supply the known model with a complete qualified
  frame and then with a partial, low-level,
  sparse, or ill-conditioned frame. Keep model
  diagnostics in each case. Publish frame candidates
  only for the qualified case.

## Envelope check

At 16,000 Hz, use one pole pair at 550 Hz with
a 600 Hz damping bandwidth. For its radius $r$
and angle $\theta$, the interior envelope peak is at

$$
f_{\rm peak}=\frac{f_s}{2\pi}
\arccos\left(\frac{(1+r^2)\cos\theta}{2r}\right)
\approx 462.496\ \mathrm{Hz}.
$$

Evaluate the whole denominator on an increasing
grid in 0.25 Hz steps from 400 to 600 Hz.
Expect the highest sampled power at 462.50 Hz.
The upper root still gives 550 Hz and a 600 Hz
damping bandwidth. Verify the distinct reported
values and their units.
