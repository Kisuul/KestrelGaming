---
name: audio-source-separation
description: Specify and evaluate audio source separation for music stems, speech, or anonymous streams. Use for source identity, stem alignment, SI-SDR, signed gain, inactive-source leakage, and mixture reconstruction.
---

# Audio source separation

Use [channel mapping](../audio-channel-mapping/SKILL.md) if a channel
layout or route needs verification before scoring. Use
[denoising evaluation](../audio-denoising-evaluation/SKILL.md) if the
objective is noise attenuation with a target-loss check.

1. **Define the targets.** Name the signals
   the separator must recover. Declare the
   mixture construction, reference taps,
   expected labels, and evaluation unit.
   [Task definition](references/SOURCE_SEPARATION_CONTRACT.md#task-definition)
2. **Qualify the support.** Match clock, rate,
   channel order, and signal units. Verify the
   signed alignment map with a known marker.
   For an additive task, check the reference sum.
   [Support and reconstruction](references/SOURCE_SEPARATION_CONTRACT.md#support-and-reconstruction)
3. **Fix the source mapping.** Match named
   stems by label. Assign anonymous streams
   across the full unit. Keep the mapping
   for every diagnostic window. Record ties
   and unpaired sources.
   [Source identity](references/SOURCE_SEPARATION_CONTRACT.md#source-identity)
4. **Score the matched sources.** Use the
   same support for SI-SDR and the mixture
   baseline. Keep signed gain, raw error,
   and inactive-target leakage. Score the
   estimate sum independently.
   [Source measurements](references/SOURCE_SEPARATION_CONTRACT.md#source-measurements)
5. **Inspect the failures.** Verify the
   gain and stem-switch controls. Use
   held-out material to diagnose bleed,
   identity switches, and artifacts.
   [Validation cases](references/VALIDATION_CASES.md) ·
   [Reporting](references/SOURCE_SEPARATION_CONTRACT.md#reporting)

[Offline reference](references/SOURCE_SEPARATION_CONTRACT.md#offline-reference)
