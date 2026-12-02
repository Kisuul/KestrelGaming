---
name: audio-surround-analysis
description: Audit labeled surround audio routes and fold-downs. Use for channel identity, per-channel probes, sample headroom, summed power, LFE content, and bass management at a declared output tap.
---

# Surround analysis

1. **Identify the route.** Record the ordered
   source labels, layout, clock, and tap.
   Identify the renderer and the destination
   labels. Use the ordering rule for the
   actual source format.
   [Measurement boundaries](references/SURROUND_ANALYSIS_CONTRACT.md#measurement-boundaries)
2. **Probe each source.** Use one active
   channel at a time. Check the output
   location, polarity, gain, and timing.
   Record intentional exclusions and any
   unexpected output.
   [Routing checks](references/SURROUND_ANALYSIS_CONTRACT.md#routing-checks)
3. **Measure the sum.** Calculate the peak
   bound from the route coefficients.
   Measure the rendered sample peak and
   mean square. Keep the effect of channel
   correlation in the power comparison.
   [Headroom and power](references/SURROUND_ANALYSIS_CONTRACT.md#headroom-and-power)
4. **Trace the bass feeds.** Test LFE and
   main-channel bass with separate probes.
   Check the subwoofer feed and the main
   outputs. Record the crossover and the
   gain applied to each path.
   [LFE and bass management](references/SURROUND_ANALYSIS_CONTRACT.md#lfe-and-bass-management)
5. **Verify the measured output.** Match
   channel labels, units, clock, and tap.
   Compare the rendered and measured
   samples over the common valid interval.
   Inspect the signed residual.
   [Output comparison](references/SURROUND_ANALYSIS_CONTRACT.md#output-comparison)

Use [channel mapping](../audio-channel-mapping/SKILL.md)
for format order and explicit permutations.
Use [programme loudness](../audio-program-loudness/SKILL.md)
for weighted programme measurements.
[Fixture values](references/VALIDATION_CASES.md) ·
[Optional offline reference](references/SURROUND_ANALYSIS_CONTRACT.md#offline-reference)
