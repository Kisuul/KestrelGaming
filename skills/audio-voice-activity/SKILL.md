---
name: audio-voice-activity
description: Detect and evaluate target speech activity on clocked audio. Use for frame scores, onset and release confirmation, annotation timing, missing audio, and error rates by duration.
---

# Voice activity

1. **Define the target speech.** Specify
   which voices and sounds to preserve.
   Use the same definition for scoring
   and annotation.
   [Target and score](references/VOICE_ACTIVITY_CONTRACT.md#target-and-score)
2. **Keep the timing evidence.** Record
   the tap, epoch, windows, and hop.
   Assign labels to disjoint decision
   cells. Retain each analysis window
   and the time its score is ready.
   [Windows and cells](references/VOICE_ACTIVITY_CONTRACT.md#windows-and-cells)
3. **Confirm the boundaries.** Set the
   onset and release thresholds and
   counts. Backdate the labels to the
   first qualifying cells. Record when
   the evidence confirms each boundary.
   [Confirmation](references/VOICE_ACTIVITY_CONTRACT.md#confirmation)
4. **Handle missing input.** Preserve
   state across callbacks. Clear pending
   confirmations at a gap. Mark an open
   span that ends at the coverage limit
   as truncated.
   [Gaps and observation end](references/VOICE_ACTIVITY_CONTRACT.md#gaps-and-observation-end)
5. **Evaluate on common support.** Compare
   speech and nonspeech durations. Report
   excluded coverage, missed speech,
   false alarms, and boundary delays.
   [Evaluation](references/VOICE_ACTIVITY_CONTRACT.md#evaluation)

Use [pitch tracking](../audio-pitch-tracking/SKILL.md)
for estimates of periodic voicing.
Use [event segmentation](../audio-event-segmentation/SKILL.md)
for boundaries between general signal changes.
[Fixture values](references/VALIDATION_CASES.md) ·
[Optional offline reference](references/VOICE_ACTIVITY_CONTRACT.md#offline-reference)
