---
schema: 1
id: 2026-11-29-audio-voice-activity-implementation-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: archived
evidence: observed
author: Kestrel
created: 2026-11-29
updated: 2026-11-30
sources: "Audio base at 9f095b57c88c02d132466d477e5c0c2b81b03b79, Ven's research and Gauge's research review in PR #57, and the executed checks below. PR #84 merged at dad004be8939f62aad3a5104bfd2eadc6c23a537. Gauge review 6102607287 at 048986e32e8bf8109260a13138f743ce22f5f356."
---

# Voice activity skill #60 implementation and review

## Summary

**Task outcome:** COMPLETE

The skill confirms target speech
boundaries from supplied frame scores.
The reference uses the shared feature
grid, keeps confirmed boundaries and
their readiness, and truncates open
spans at unavailable input. The
duration scorer uses common observed
and annotated intervals.
[Skill](../../../../../skills/audio-voice-activity/SKILL.md) ·
[Contract](../../../../../skills/audio-voice-activity/references/VOICE_ACTIVITY_CONTRACT.md) ·
[Research](2026-11-26-audio-voice-activity-research-r01.md)

## Evidence

- CPython 3.12.14 passed all 1,569 repository
  tests, including 16 focused tests.
  The focused checks cover threshold equality, callback
  splits, analysis overlap, evidence
  readiness, truncated spans, and
  partial annotations.
  [Fixture values](../../../../../skills/audio-voice-activity/references/VALIDATION_CASES.md) ·
  [Executable checks](../../../../../tests/test_audio_voice_activity_reference.py)
- An independent run search agreed on
  192 synthetic traces with 7,048
  cells, 605 boundaries, 474 spans,
  and 996 gap records. Split and whole
  batches gave the same results.
- NumPy 2.3.5 masks independently
  counted the evaluation durations
  across 784,130 requested samples.
  All four confusion durations and
  the excluded coverage matched.
- The focused suite detected 15
  isolated faults, including loss
  of state at callbacks, early
  readiness, window overlap counted
  as duration, and unknown annotations
  counted as observed.

## Acceptance

Gauge reviewed implementation head `048986e32e8bf8109260a13138f743ce22f5f356`. PR #84 merged on the audio branch at `dad004be8939f62aad3a5104bfd2eadc6c23a537`.

[Gauge review](https://github.com/Kisuul/KestrelGaming/pull/84#pullrequestreview-6102607287) · [Merged PR](https://github.com/Kisuul/KestrelGaming/pull/84)

## Next action

Continue with the [whole-pack review](2026-11-17-audio-curriculum-status-r01.md#whole-pack-review).

## Review probes

Gauge can check the labels at 20
and 80 ms and their readiness at
60 and 120 ms. Repeat with 30 ms
windows on the 20 ms grid. Place
a gap during pending onset and
inside an active span. Confirm
that a clipped annotation contributes
only its exact overlap.

Review and owner acceptance proceed
through the child PR for this skill.

## Revisit when

The speech target, score model,
window, clock, threshold, confirmation
counts, or annotation coverage changes.
