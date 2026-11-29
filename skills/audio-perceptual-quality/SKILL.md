---
name: audio-perceptual-quality
description: Evaluate perceived audio quality with listening tests, qualified predictors, and paired signal diagnostics. Use for method selection, error localization, comparison paths, and rating aggregation.
---

# Perceptual quality

1. **Choose the evidence.** State
   the decision, material, expected
   impairment, and listening condition.
   Choose a listening method or a
   predictor for those conditions.
   [Methods and conditions](references/PERCEPTUAL_QUALITY_CONTRACT.md#methods-and-conditions)
2. **Control the comparison.** Pin
   the test method or model. Record
   the playback setup, reference,
   taps, channels, and any change
   to the predictor input.
   [Comparison path](references/PERCEPTUAL_QUALITY_CONTRACT.md#comparison-path)
3. **Locate signal changes.** Align
   the two captures. Measure error
   on complete windows. Keep the
   paired counts, worst window
   locations, and trailing support.
   [Paired error](references/PERCEPTUAL_QUALITY_CONTRACT.md#paired-error)
4. **Aggregate the ratings.** Report
   counts and means by system and
   clip. Apply the declared clip
   weights. Record missing ratings
   and target weight coverage.
   [Rating aggregation](references/PERCEPTUAL_QUALITY_CONTRACT.md#rating-aggregation)
5. **Report the result.** State the
   scoring method, scale, coverage,
   and uncertainty. Use synthetic
   cases to check the arithmetic.
   [Validation cases](references/VALIDATION_CASES.md)

Use [speech intelligibility](../audio-speech-intelligibility/SKILL.md)
for recovery of target speech.
Use [loopback latency](../audio-loopback-latency/SKILL.md)
to measure arrival offsets.
[Offline reference](references/PERCEPTUAL_QUALITY_CONTRACT.md#offline-reference)
