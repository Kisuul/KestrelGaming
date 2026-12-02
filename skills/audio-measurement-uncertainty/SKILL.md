---
name: audio-measurement-uncertainty
description: Build and review audio measurement uncertainty budgets. Use for absolute or paired levels, common calibration terms, repeated readings, signed sensitivities, covariance propagation, and standard or expanded uncertainty.
---

# Audio measurement uncertainty

Use [microphone calibration](../audio-microphone-calibration/SKILL.md)
to establish the calibration inputs to a pressure budget. Use
[reference validation](../audio-reference-validation/SKILL.md) when the
processing method needs an independent check.

1. **Define the measurand.** State the
   estimator, tap, reference, support,
   and conditions. Apply justified
   corrections and record their inputs.
   [Measurement model](references/MEASUREMENT_UNCERTAINTY_CONTRACT.md#measurement-model)
2. **Build the budget.** Record the
   source, units, standard uncertainty,
   and evidence for each input. Identify
   shared terms and repeat effects.
   [Inputs and dependence](references/MEASUREMENT_UNCERTAINTY_CONTRACT.md#inputs-and-dependence)
3. **Propagate the budget.** Use signed
   sensitivities in covariance order.
   Qualify the matrix and check the
   adequacy of first-order propagation.
   [Propagation](references/MEASUREMENT_UNCERTAINTY_CONTRACT.md#propagation)
4. **Report the result.** Give the
   combined standard uncertainty and
   its units. State the basis for any
   coverage factor or coverage interval.
   [Reporting](references/MEASUREMENT_UNCERTAINTY_CONTRACT.md#reporting)

[Validation cases](references/VALIDATION_CASES.md) ·
[Offline reference](references/MEASUREMENT_UNCERTAINTY_CONTRACT.md#offline-reference)
