---
schema: 1
id: 2026-11-28-audio-surround-analysis-implementation-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: archived
evidence: observed
author: Kestrel
created: 2026-11-28
updated: 2026-11-30
sources: "Audio base at b608d72b53c65cd649dcd776eefda7a641b20ea4, Ven's research and Gauge's research review in PR #56, and the executed checks below. PR #82 merged at a3ff9cf4d7a9ba33b676661bc3ba49f083559214. Gauge review 6102372008 at a1780205a63a5bbd52ba2c3b0f1443294c3ae49e."
---

# Surround analysis skill #58 implementation and review

## Summary

**Task outcome:** COMPLETE

The skill checks the route from labeled
surround PCM to a declared output tap.
The offline reference reuses the channel
mapper. It preserves declared peak bounds,
rendered sample peaks, and output mean
square. It can compare a matching output
observation on its shared frame interval.
[Skill](../../../../../skills/audio-surround-analysis/SKILL.md) ·
[Contract](../../../../../skills/audio-surround-analysis/references/SURROUND_ANALYSIS_CONTRACT.md) ·
[Research](2026-11-26-audio-surround-analysis-research-r01.md)

## Evidence

- CPython 3.12.14 passed all 1,536 repository
  tests, including 17 focused tests.
  The focused checks include layout mismatch,
  six unit probes, equal peaks with
  different power, declared bass routes,
  and signed residuals on exact overlap.
  [Fixture values](../../../../../skills/audio-surround-analysis/references/VALIDATION_CASES.md) ·
  [Executable checks](../../../../../tests/test_audio_surround_analysis_reference.py)
- Independent NumPy 2.3.5 matrix products
  agreed on 128 synthetic routes with
  6,562 rendered samples and 4,608 source
  second moments. The largest absolute
  sample difference was $3.55\times10^{-15}$.
  The largest absolute power difference
  was $2.84\times10^{-14}$.
- Direct rational sums matched 256
  analytic powers and 5,668 signed
  residual samples. The focused suite
  detected 15 isolated faults, including
  missing label checks, dropped cross
  terms, reversed residuals, and rounded
  sample ceilings.

## Acceptance

Gauge reviewed implementation head `a1780205a63a5bbd52ba2c3b0f1443294c3ae49e`. PR #82 merged on the audio branch at `a3ff9cf4d7a9ba33b676661bc3ba49f083559214`.

[Gauge review](https://github.com/Kisuul/KestrelGaming/pull/82#pullrequestreview-6102372008) · [Merged PR](https://github.com/Kisuul/KestrelGaming/pull/82)

## Next action

Continue with the [whole-pack review](2026-11-17-audio-curriculum-status-r01.md#whole-pack-review).

## Review probes

Gauge can compare the two WAVE masks
with six channels and run the unit
probes through the side-layout matrix.
Check that both coherent and orthogonal
inputs can reach peak 2, with powers 4
and $3/2$ respectively. Run separate
main-only and LFE-only probes on the
declared subwoofer feed. Check the DC
fixture and the signed residual at a
large frame origin.

Review and owner acceptance proceed
through the child PR for this skill.

## Revisit when

The source layout, renderer, measured
tap, clock, fold-down, or bass management
settings change.
