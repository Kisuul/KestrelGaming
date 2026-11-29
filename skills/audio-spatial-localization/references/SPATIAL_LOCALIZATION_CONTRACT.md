# Spatial localization contract

[Geometry](#geometry-and-model) · [Timing and bounds](#clock-sign-and-bounds) ·
[Measurement evidence](#measurement-evidence) · [Candidate comparison](#candidate-comparison) ·
[Verification](#result-and-verification) · [Offline reference](#offline-reference)

## Geometry and model

Map each receiver channel to its coordinates.
Record the origin, axes, units, and source region.
Use one source in a declared plane for the
finite comparison. Declare the speed of sound
$c>0$ in metres per second. Record its basis
and the geometry and timing uncertainties.

For a source at $\mathbf s$ and receivers at
$\mathbf r_i,\mathbf r_j$, predict the delay in
seconds from the distance difference. For a
far-field source, let $\hat{\mathbf s}$ be the
unit vector from the array toward the source.

$$
\tau_{ij}(\mathbf s)=\frac{\|\mathbf s-\mathbf r_j\|-\|\mathbf s-\mathbf r_i\|}{c},
\qquad
\tau_{ij}(\hat{\mathbf s})\approx-\frac{(\mathbf r_j-\mathbf r_i)\cdot\hat{\mathbf s}}{c}.
$$

Check the plane-wave approximation against
the distance model at relevant source ranges.
Choose the model that meets the required
delay accuracy. A pair along $+x$ gives
$\tau_{ij}=-(d/c)\sin\theta$ when $\theta$ is
measured from broadside $+y$ toward $+x$ and
the receiver spacing is $d$. Specify the
searched sector. Two mirror directions can
share the same projection. Two near-field
positions can share the same distance difference.
[Propagation and delay geometry](https://link.springer.com/article/10.1186/s13636-024-00377-z)

## Clock, sign, and bounds

Retain a synchronized capture with the
epoch, tap, sample intervals, and exact rate
$f_s$. Establish a clock mapping for separate
devices before pairing samples. Verify the
receiver delays with a shared timing reference.
Treat gaps or clock resets as separate
observations.

Select reference $i$ and measurement $j$ in
that order. Positive measured lag $l$ means
$j$ is later. Let $k_i,k_j$ be the calibrated
latencies in samples on the observation clock.
The propagation estimate in samples is
$l-(k_j-k_i)$. A channel swap changes the
sign of the measured lag and the calibration
difference.

The nominal propagation bound is
$B=f_s\|\mathbf r_j-\mathbf r_i\|/c$ in
samples. Let $\Delta=k_j-k_i$ and let $m$
be the declared uncertainty margin in samples.
Search the inclusive integer raw lag range

$$
\left[\left\lceil\Delta-B-m\right\rceil,\,
      \left\lfloor\Delta+B+m\right\rfloor\right].
$$

Intersect this interval with the lags that
have observed overlap. Report the requested
and evaluated bounds. Flag a corrected lag
outside the nominal bound when it fits within
the margin. For a corrected delay $q$, test
the expanded bound by comparing
$\big(\max(0,|q|-m)c/f_s\big)^2$ with the
squared receiver spacing. Preserve equality
at a sample boundary.
[Sample clocks](../../audio-timebase-sync/SKILL.md) ·
[Cross-correlation sign and support](../../audio-cross-correlation/references/CROSS_CORRELATION_CONTRACT.md#clock-and-lag)

## Measurement evidence

Use signed linear correlation for the pair
lags. Check the observation level, cross
product, and number of paired samples. If the
overlap varies enough to affect the score,
select a reference interval with measurement
guard samples for the full evaluated range.
Retain both intervals for each hypothesis.

Use positive maxima when the measured paths
have the same polarity. For unknown polarity,
compare absolute scores and retain their signs.
Document the score floor and the allowed
difference from the best eligible score.
Preserve ties and near-best lags supported by
that rule. Check an edge peak against the
evaluated interval and the measurement support.
A repeated or narrowband signal can give
several equal peaks. A reflection can produce
a strong peak with different timing.

For a spectral comparison, use the cross
product $X_i^*X_j$. Record the frequency mask.
On nonzero qualified bins, GCC-PHAT divides
the complex product by its magnitude.
Compare that lag curve with the unweighted
measurement. A steered response method
evaluates pair lag scores at the model's
predicted delays. Declare its weights and
interpolation when using it.
[Correlation and weighting](../../audio-cross-correlation/references/CROSS_CORRELATION_CONTRACT.md#verify-fft-and-refinements) ·
[Generalized correlation](https://doi.org/10.1109/TASSP.1976.1162830) ·
[GCC-PHAT and steered response](https://link.springer.com/article/10.1186/s13636-024-00377-z)

## Candidate comparison

Specify the search region and its candidate
positions or directions. Use the same set
of required pairs for every candidate. Convert
the modeled delay to samples with $f_s$.
Compare the unrounded model delay with the
corrected hypotheses for that pair.

Use a fit tolerance in samples for each
pair. Include estimation uncertainty and
the effects of the lag grid. A candidate
passes a pair when at least one hypothesis
has an absolute residual at or below the
tolerance. Retain the closest hypotheses
and every hypothesis within tolerance.
Keep a candidate when all required pairs
pass.

| Evidence | Result |
| --- | --- |
| A required pair has no qualified lag | Insufficient pair evidence. Retain available pair diagnostics. |
| All pairs qualify and every candidate fails a pair | No supported candidate on the tested grid. |
| Exactly one candidate passes all pairs | One supported candidate on the tested grid. |
| Several candidates pass all pairs | Ambiguous on the tested grid. Retain all supported candidates. |

## Result and verification

Report the geometry, tested model, region
and spacing, sample timing, pair support,
and residuals. Use additional independent
receiver geometry when several candidates
share delays. Near endfire, propagate the
delay interval through the angle mapping.
Use the part of that interval within the
nominal projection bound for the stated
speed and spacing.

For three ordered pair hypotheses from the
same event, check closure with
$q_{ij}+q_{jk}-q_{ik}$. Compare its magnitude
with the combined uncertainty. A consistent
reflection can also pass the check. Measure
known source locations before assigning
accuracy. Check alternate paths, model
adequacy, or signal support when the
residuals exceed tolerance.
[Fixture values](VALIDATION_CASES.md)

## Offline reference

The [reference](../scripts/reference_spatial_localization.py)
uses the pack's capture and cross-correlation
records. Supply one capture, the array
profile, and distinct positions or distinct
directions. Use the optional half-open
reference interval to crop the reference
channels within the same capture. Each
direction is a nonzero vector in the
declared plane.

The reference uses overlap cosine and
preserves eligible lags at or above the
larger of the score floor and the best
score minus slack. Both limits use squared
cosine, with lags of the allowed polarity.
Zero slack keeps the complete top tie.
Keep the sign with each observed score.

Use up to eight receivers, 1,024 capture
frames, and 1,024 candidates in one model.
The correlation limit is 1,048,576
reference frames times feasible lags,
summed over pairs. The fit limit is 262,144
candidate and hypothesis combinations,
with one term for an empty pair.

Represent geometry, rates, and offsets
exactly as supplied. The physical bounds
and fit decisions use squared comparisons.
Predictions preserve a signed difference of
roots. The decimal lag and residual fields
give rounded display values. Read the
underlying projection and matches for a
boundary decision.
