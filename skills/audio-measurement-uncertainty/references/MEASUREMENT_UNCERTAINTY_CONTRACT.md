# Audio measurement uncertainty contract

[Measurement model](#measurement-model) ·
[Inputs and dependence](#inputs-and-dependence) ·
[Propagation](#propagation) ·
[Reporting](#reporting) ·
[Offline reference](#offline-reference)

## Measurement model

State the measurand and the estimate. Record the measurement
tap, channel, reference level, weighting or bandwidth, sample
support, and conditions. Identify the relevant instrument and
calibration state. Specify the estimator, such as an absolute
SPL, a paired level difference, an arithmetic mean of dB
readings, or a level derived from pooled linear power.
Derive the sensitivities for the selected estimator.

Apply justified corrections with their signs. Record their
estimated values and uncertainties with the other inputs.
Link the budget to the calibration evidence and the measured
quantity.
[SPL metering](../../audio-spl-metering/SKILL.md) ·
[Microphone calibration](../../audio-microphone-calibration/SKILL.md) ·
[Analysis provenance](../../audio-analysis-provenance/SKILL.md)

## Inputs and dependence

For each input record its estimate, unit, standard uncertainty,
evaluation method or distribution, and evidence. Type A uses
statistical analysis of observations. For independent repeats
under the declared model, the estimated standard uncertainty
of a mean is $s/\sqrt n$. For dependent observations, include
the dependence of the repeats in the model.

Type B evaluates uncertainty from other information. If a
certificate gives expanded uncertainty, use its stated factor
to obtain the standard uncertainty on the same scale. A
rectangular distribution with half-width $a$ gives
$a/\sqrt{3}$ when that distribution fits the evidence. Type A
and Type B describe the evaluation method. Either can have
dependent terms.
[NIST Type A](https://www.nist.gov/pml/nist-technical-note-1297/nist-tn-1297-3-type-evaluation-standard-uncertainty) ·
[NIST Type B](https://www.nist.gov/pml/nist-technical-note-1297/nist-tn-1297-4-type-b-evaluation-standard-uncertainty) ·
[Probability and statistics](../../math-probability-statistics/SKILL.md)

Identify each shared cause and the measurements it affects.
Check instrument, gain path, channel, band, timing, and drift
before assigning a common calibration term. Use equal
covariance contributions for the same offset only when the
model supports equal influence. The sensitivities determine
whether the effects cancel in a difference. A shared term in
an absolute mean keeps its contribution as the independent
repeat term falls.

Record independent, shared, or partly shared terms with the
evidence for each relationship. Treat unresolved covariance
as missing evidence. Report justified scenarios with their
assumptions when they help bound the decision.

## Propagation

For $y=f(x)$, evaluate the signed sensitivity row $J$ at the
input estimates. Set $C_{ii}=u_i^2$. An entry $C_{ij}$ is a
covariance in the product of the two input units. Use the same
input order for sensitivities and matrix rows and columns.

$$
u_c^2(y)=JCJ^{\mathsf T}
=\sum_i J_i^2 C_{ii}+2\sum_{i<j}J_iJ_jC_{ij},\qquad
u_c(y)=\sqrt{u_c^2(y)}.
$$

Check matrix shape and finite entries, symmetry, and
positive semidefiniteness. Valid covariance may be singular.
A zero-variance input has zero covariance with every other
input. Check the full matrix. Pairwise bounds and the
selected output variance can pass for an invalid matrix.

The expression is exact for a linear model. For a nonlinear
model it is a first-order calculation. For example, with
positive RMS pressure $p$ and fixed reference $p_0$,
$20\log_{10}(p/p_0)$ has sensitivity $20/(p\ln 10)$ to $p$.
Check the linear approximation over the input distribution.
For important nonlinearity, use a propagation method suited
to the joint distribution and its valid domain. Record the
model, dependence, and interval rule.
[JCGM 100](https://www.bipm.org/en/doi/10.59161/jcgm100-2008e) ·
[NIST law of propagation](https://www.nist.gov/pml/nist-technical-note-1297/nist-tn-1297-appendix-law-propagation-uncertainty) ·
[JCGM 101](https://www.bipm.org/en/doi/10.59161/jcgm101-2008)

## Reporting

Report the estimate, $u_c$, and the output units with the
conditions, estimator, and budget assumptions. If using
expanded uncertainty $U=k u_c$, record the factor and its
basis. State coverage probability when the distribution and
uncertainty-estimation basis justify it. A normal result with
known standard deviation has about 95.45% coverage at $k=2$.
With estimated variance, skew, or a different output
distribution, choose a method that supports the intended
coverage. Report interval endpoints where appropriate.

Keep measurement uncertainty, instrument acceptance limits,
and numerical fixture tolerances distinct. Use the bounded
cases to check arithmetic and reporting, and use the
calibration and observation evidence to support a physical
measurement budget.
[NIST expanded uncertainty](https://www.nist.gov/pml/nist-technical-note-1297/nist-tn-1297-6-expanded-uncertainty) ·
[Reference validation](../../audio-reference-validation/SKILL.md)

## Offline reference

[Reference](../scripts/reference_measurement_uncertainty.py) ·
[Validation cases](VALIDATION_CASES.md) ·
[Regression checks](../../../tests/test_audio_measurement_uncertainty.py)

Supply up to 32 named inputs with units and signed
sensitivities, a covariance matrix in that order, and an output
unit. Supply exact zero entries where the model establishes
zero covariance. Supply an explicit missing entry for an
unknown value, mirrored across the diagonal. An incomplete
matrix produces a list of missing entries and unavailable
uncertainty. A complete matrix is checked before propagation.

The reference preserves the represented inputs and evaluates
variance with exact rational arithmetic. Standard and
expanded uncertainty are rounded from their squared values.
It reports a range error when a requested root exceeds the
finite output range or rounds a positive value to zero.
A coverage declaration carries a positive factor and its
stated basis. Use the measurement evidence to justify both
the supplied covariance and any probability claim.
