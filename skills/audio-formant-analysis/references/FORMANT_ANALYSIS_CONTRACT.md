# Formant analysis contract

## Frame and fit

A formant is a resonance of the vocal tract. Use the
short-time spectral envelope to estimate its frequency.
A pitched source excites that envelope at harmonic
frequencies. Harmonic spacing determines how much
information the frame supplies about the envelope.
Inspect the spacing near each candidate.
[Pitch tracking](../../audio-pitch-tracking/SKILL.md) ·
[Vallabha and Tuller (2002)](https://doi.org/10.1016/S0167-6393(01)00049-8)

Record the tap, channel, units, and clock epoch. Record
the input rate, resampling method, fit rate $f_s$, and
ceiling in Hz. Use $0<\mathrm{ceiling}\le f_s/2$.
Changing the ceiling can change the model if it changes
the band or rate used in the fit. Apply an output frequency
mask as a candidate gate after the fit. Praat Burg
analysis resamples to twice its configured formant ceiling.
[Praat Burg settings and algorithm](https://praat.org/manual/Sound__To_Formant__burg____.html)

Declare the analysis interval $[s,e)$ in fit-clock
samples. Record the window shape, hop, pre-emphasis,
and LPC estimator and version. Include filter history
and resampler delay in the frame alignment. Use
$(s+e-1)/2$ for the center of these sample positions.
Record when the samples and the estimate are ready.
Keep the estimate's support time and release time as
separate fields. Mark gaps and partial windows explicitly.
[Frame geometry](../../audio-spectrogram-waterfall/references/STFT_WATERFALL_CONTRACT.md#frame-geometry) ·
[Timebases](../../audio-timebase-sync/SKILL.md)

Fit the model on the declared support. Use this real,
order-$p$ prediction convention.

$$
e[n]=x[n]+\sum_{k=1}^{p}a_k x[n-k],\qquad
A(z)=1+\sum_{k=1}^{p}a_k z^{-k}.
$$

Here $e[n]$ is the prediction error and $x[n]$ is the
fit input after preprocessing. For predictor weights
$b_k$ in $\hat x[n]=\sum b_k x[n-k]$, use $a_k=-b_k$.
Divide all coefficients by the leading coefficient
when the estimator supplies an unnormalized denominator.

## Fit qualification

Check the frame before using its poles as speech estimates.

| Check | Evidence to record |
| --- | --- |
| Support and level | Record the usable samples and the level in declared units. Set a level floor for the measurement chain. |
| Model fit | Record the order, fit error, and a conditioning or rank check appropriate to the estimator. |
| Excitation | Compare harmonic spacing and spectral support near the candidate. Look for candidates that follow an isolated harmonic as pitch changes. |
| Settings | Compare plausible windows, orders, and ceilings on aligned frames. Check closely spaced and weak resonances. |

An unregularized least-squares fit with $N$ consecutive
samples and no prior history has $N-p$ rows and $p$
predictor columns. It needs at least $p$ independent rows
for a unique fit. For $N=11$ and $p=6$, only five rows
are available. For constant input, six or more identical
rows still have rank one. Evaluate the actual support
and rank rule for the estimator in use. Record any
regularization and inspect its effect on the envelope.

Low level, sparse excitation, or an ill-conditioned fit
can give poles with precise numerical coordinates.
Keep the fit status with every result. A long enough
frame and a small prediction error alone supply
insufficient evidence for a formant label. Use a
speech or equipment qualification set before choosing
defaults for the application.
[Weak and sparse fixtures](VALIDATION_CASES.md#fit-and-excitation)

## Pole conversion

Solve the monic polynomial in descending powers of $z$.

$$
P(z)=z^p A(z)=z^p+a_1z^{p-1}+\cdots+a_p.
$$

Retain all $p$ roots, including real roots, zeros at the
origin, and repeated roots. Check a scaled polynomial
residual for each root. Reconstruct the monic polynomial
from every factor $z-z_i$ and compare its coefficients
with $P$. Separate checks on individual roots can miss
a repeated copy of a valid root. Check that each nonreal
root has one conjugate partner within the declared
tolerance. Refine a sensitive solution before using
small changes in radius or angle to make a decision.
[Root verification fixtures](VALIDATION_CASES.md#root-verification)

Withhold resonance candidates for an unstable or
unit-radius model. Real roots supply no upper-plane
conjugate pair. For one upper root $z=r e^{j\theta}$ per
stable pair, use $0<r<1$ and $0<\theta<\pi$. Compute
$\theta$ with a quadrant-aware angle. Use the natural
logarithm.

$$
f=\frac{f_s\theta}{2\pi},\qquad
B=-\frac{f_s\log r}{\pi}.
$$

Both $f$ and the damping bandwidth $B$ are in Hz.
Use the rate of the fitted samples in both formulas.
Set explicit frequency and bandwidth limits. Preserve
roots outside those limits with their rejection reasons.
Near the unit circle, check numerical precision before
using a very small positive bandwidth. An unstable-root
reflection changes the model. Record the new
coefficients and recheck its envelope if you use that
policy.
[Praat LPC to formants](https://praat.org/manual/LPC__To_Formant.html)

## Envelope and tracking

For the frame model, evaluate the response over the
declared band. The unit-gain model power is

$$
\left|A\!\left(e^{j2\pi f/f_s}\right)\right|^{-2}.
$$

Check the candidate against the full response and the
observed spectrum on the same frame. Use matching
preprocessing and a declared gain convention. Refine
the grid near a peak before reporting its location or
width. Inspect the edge if the response has no
qualified interior peak. The peak depends on all
denominator terms. The pole angle can differ from
the envelope peak frequency. The pole damping
bandwidth can differ from a measured peak width.
[Broad-pole fixture](VALIDATION_CASES.md#envelope-check)

Keep the frame support, frequency, bandwidth, envelope
evidence, and rejection reasons. Mark absent estimates
as gaps. Use continuity and candidate order to associate
qualified estimates across frames. Specify any maximum
jump, allowable dropout, or smoothing delay. Keep
unobserved or interpolated values distinguishable in
downstream results. Evaluate detections, misses, swaps,
and frequency and timing errors on a matched reference
set. Include high-pitched speech and frames with
merging or weak resonances.

## Offline reference

[Reference](../scripts/reference_formant_analysis.py) ·
[Regression cases](../../../tests/test_audio_formant_analysis_reference.py)

The reference checks a real LPC model of order 1
through 16 and a supplied root set from a named
solver or exact fixture. Choose its two closed
candidate intervals and the root tolerance explicitly.
The upper frequency limit must be within the model
ceiling. Keep the root tolerance dimensionless.

For complex $v$, define $\|v\|_1=|\Re v|+|\Im v|$.
With $a_0=1$, the code checks

$$
\frac{\|P(z_i)\|_1}{\sum_{k=0}^{p}|a_k|\,\|z_i\|_1^{p-k}},
\qquad
\frac{\max_k\|c_k-a_k\|_1}{\max_k|a_k|},
$$

where $c_k$ comes from the full root product.
At a true zero root with zero scale and residual,
report a zero residual. Compare conjugate distance
with tolerance times the larger of one and the
two root norms. Match partners one-to-one, with
multiplicity. A small residual alone gives no bound
on angle or damping error for a sensitive polynomial.

For a complete stable-looking root set, the reference
also checks strict stability of the represented real
coefficients. Let $P^*(z)=z^pP(1/z)$. Check
$|a_p|<|a_0|$, then repeat the test on
$(a_0P-a_pP^*)/z$ until the order reaches zero.
This Schur reduction catches a marginal or unstable
denominator that looks stable within root tolerance.
Use $r^2$ for the radius check. Compute damping
as $B=-f_s\log(r^2)/(2\pi)$. Near unity, use the
gap $1-r^2$ to avoid losing small positive damping.
Near either real axis, use a small-angle
approximation to keep an interior angle. The
linear approximations apply at a gap or ratio
of at most $2^{-52}$.

The result retains pole diagnostics and model
and frame statuses. An unqualified fit, unavailable
frame, failed root check, or unstable model withholds
published candidates. With no frame evidence, any
reported candidates describe the model. Supply complete
fit-clock support and the upstream fit assessment to
report frame candidates. The support check requires
more samples than the prediction order. Apply the
stricter estimator-specific checks during the fit.

Sample the envelope independently of the root check
at up to 1,024 increasing frequencies from DC
through Nyquist. An unavailable power value marks
a denominator null at the represented grid evaluation.
Use sufficient numerical precision to resolve
near-null response values. Supply coefficients
from the fit and the complete root set from the
solver. Associate qualified candidates across frames
after this check.
