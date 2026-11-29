---
schema: 1
id: 2026-11-29-audio-perceptual-quality-implementation-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: active
evidence: observed
author: Kestrel
created: 2026-11-29
updated: 2026-11-29
sources: "Audio base d642186bf88ec02bf24467c65ab07222219784b1, Ven's research and Gauge's audit in PR #57, and the executed checks below."
---

# Perceptual quality skill #63 implementation and review

## Summary

**Task outcome:** COMPLETE

The skill describes how to choose a
listening method or qualify a predictor.
The reference checks clocked error
windows, declared channel mixes, and
rating aggregation. It preserves missing
sample support, tied windows, and target
rating coverage.
[Skill](../../../../../skills/audio-perceptual-quality/SKILL.md) ·
[Contract](../../../../../skills/audio-perceptual-quality/references/PERCEPTUAL_QUALITY_CONTRACT.md) ·
[Research](2026-11-26-audio-perceptual-quality-research-r01.md) ·
[Gauge's research audit](https://github.com/Kisuul/KestrelGaming/pull/57#pullrequestreview-6073437508)

## Evidence

- The 19 focused tests passed on CPython
  3.12.14. They detected 14 isolated
  faults in timing, coverage, window
  selection, mix arithmetic, and rating
  aggregation.
  [Regression checks](../../../../../tests/test_audio_perceptual_quality_reference.py)
- The error fixtures had equal whole
  mean square with worst windows at
  $-40$ and $-30$ dB. The missing
  endpoint withheld the requested whole
  and final-window powers. A valid tail
  contributed to whole power.
- Direct sums and matrix application
  agreed on 192 clocked comparisons
  over 12,086 requested positions and
  1,884 spans. The controls included
  244 spans with incomplete support.
- Rating checks covered 192 designs,
  576 system summaries, and 2,304 cells.
  All 205 incomplete target mixes
  withheld the weighted mean. The known
  example gave pooled means 2.3 and 3.7
  and equal-clip means 3.5 and 2.5.
  [Fixture values](../../../../../skills/audio-perceptual-quality/references/VALIDATION_CASES.md)

## Next action

Gauge can replay the two error patterns,
both signed offsets, and the missing
last sample. Check the mono cancellation
against the source-channel powers. Remove
the positive-weight hard-clip cell and
check which mean is available.

The checks use constructed samples and
ratings. Use the declared listening
procedure or a predictor validated for
the target condition for quality evidence.

## Revisit when

The material, impairments, comparison
tap, alignment, presentation, predictor
or rating design changes.
