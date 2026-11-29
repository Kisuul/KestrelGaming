---
name: audio-speaker-alignment
description: Align two measured speaker paths across a crossover band. Use when comparing delay, gain, or polarity from complex transfers at one or more receiver positions, or when checking the measured combined output against a prediction.
---

# Speaker alignment

1. **Set the target.** Specify the overlap band,
   receiver positions, target level, gains, and
   delay budget. Record the delay step and polarity
   controls the system can apply.
   [Measurement plan](references/SPEAKER_ALIGNMENT_CONTRACT.md#measurement-plan)
2. **Measure each path.** Use a common stimulus and
   reference tap. Keep the receiver fixed for both
   takes at each position. Match the response
   windows on the shared reference. Check the
   arrival and record any advance applied when
   storing a trace.
   [Timing and support](references/SPEAKER_ALIGNMENT_CONTRACT.md#timing-and-support)
3. **Predict the sum.** Restore stored timing offsets
   once. Apply the gain and delay to each path.
   Apply the polarity setting to B. Add the complex
   responses at each qualified frequency. Include
   both added delays in the latency report.
   [Coherent sum](references/SPEAKER_ALIGNMENT_CONTRACT.md#coherent-sum)
4. **Compare settings over the band.** Use the same
   positions and frequencies for each setting.
   At fixed gains, compare the weakest fraction of
   in-phase power. Keep near-tied settings and check
   output level and headroom. Withhold the shared
   rank if a required measurement is missing or
   fails qualification.
   [Setting comparison](references/SPEAKER_ALIGNMENT_CONTRACT.md#setting-comparison)
5. **Measure both paths together.** Use the selected
   controls at each required position. Compare the
   measured complex response with the prediction.
   Check repeatability when the residual exceeds
   the measurement tolerance.
   [Combined measurement](references/SPEAKER_ALIGNMENT_CONTRACT.md#combined-measurement)

Use [impulse response](../audio-impulse-response/SKILL.md)
to recover the path response. Use
[cross-correlation](../audio-cross-correlation/SKILL.md)
for coarse lag and [group delay](../audio-group-delay/SKILL.md)
for local phase slope.
[Fixture values](references/VALIDATION_CASES.md) ·
[Optional offline reference](references/SPEAKER_ALIGNMENT_CONTRACT.md#offline-reference)
