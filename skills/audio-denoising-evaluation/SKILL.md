---
name: audio-denoising-evaluation
description: Evaluate audio denoising and speech enhancement. Use for paired input and output tests, noise attenuation, target gain and loss, SI-SDR, inactive-target residual noise, processing delay, and speech quality evidence.
---

# Denoising evaluation

Use [voice activity](../audio-voice-activity/SKILL.md) when target-speech
intervals need review. Use [perceptual quality](../audio-perceptual-quality/SKILL.md)
when the result makes a claim about perceived quality.

1. **Define the test.** Identify the
   wanted signal and the interference.
   Use the unprocessed input as the
   baseline. Choose activity, level,
   and noise conditions before you
   inspect the output.
   [Test design](references/DENOISING_EVALUATION_CONTRACT.md#test-design)
2. **Qualify the support.** Match the
   taps, clock, rate, units, and
   channel order. Verify alignment
   and retain measured delay. Check
   the clean target and noise sum
   against the input.
   [Support and baseline](references/DENOISING_EVALUATION_CONTRACT.md#support-and-baseline)
3. **Measure the tradeoff.** Report
   target gain and raw error with
   SI-SDR. Check the noise component,
   unexplained residual, and total
   power on inactive-target intervals.
   [Controlled measurements](references/DENOISING_EVALUATION_CONTRACT.md#controlled-measurements)
4. **Report application evidence.**
   Check quiet targets, noise bursts,
   and missing samples. Keep speech,
   background, and overall quality
   evidence separate. Use intelligibility
   evidence when understanding matters.
   [Listening and reporting](references/DENOISING_EVALUATION_CONTRACT.md#listening-and-reporting)

[Validation cases](references/VALIDATION_CASES.md) ·
[Offline reference](references/DENOISING_EVALUATION_CONTRACT.md#offline-reference)
