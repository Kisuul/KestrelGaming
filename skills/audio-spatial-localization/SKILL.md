---
name: audio-spatial-localization
description: Estimate acoustic source position or direction of arrival from synchronized microphone signals. Use for signed pair delays, delay bounds, near-field and far-field geometry, and ambiguous location candidates.
---

# Spatial localization

1. **Define the geometry.** Map receiver channels
   to coordinates in metres. Specify the axes,
   sound speed, source region, and required pairs.
   Select a distance or plane-wave model.
   [Geometry and model](references/SPATIAL_LOCALIZATION_CONTRACT.md#geometry-and-model)
2. **Establish the timing.** Use one synchronized
   observation. Calibrate the receiver latencies.
   Use positive delay when the second receiver is
   later. Set each raw lag range from its spacing,
   timing correction, and uncertainty.
   [Clock, sign, and bounds](references/SPATIAL_LOCALIZATION_CONTRACT.md#clock-sign-and-bounds)
3. **Qualify the pair delays.** Check signal level
   and observed overlap. Keep competing lags.
   Inspect peaks at the search edge. Check for
   periodic signals and reflections.
   [Measurement evidence](references/SPATIAL_LOCALIZATION_CONTRACT.md#measurement-evidence)
4. **Compare the candidate locations.** Predict
   each candidate's delays on the required pairs.
   Keep candidates within the declared residual
   tolerance on every pair. Show missing evidence
   and competing locations.
   [Candidate comparison](references/SPATIAL_LOCALIZATION_CONTRACT.md#candidate-comparison)
5. **Verify the result.** Check the residuals and
   compare measurements from known source
   locations. Report the tested region and the
   available accuracy evidence.
   [Result and verification](references/SPATIAL_LOCALIZATION_CONTRACT.md#result-and-verification)

Use [cross-correlation](../audio-cross-correlation/SKILL.md)
for lag measurement and [phase and coherence](../audio-phase-coherence/SKILL.md)
for cross-spectrum evidence. Use [speaker alignment](../audio-speaker-alignment/SKILL.md)
to adjust a measured crossover.
[Fixture values](references/VALIDATION_CASES.md) ·
[Optional offline reference](references/SPATIAL_LOCALIZATION_CONTRACT.md#offline-reference)
