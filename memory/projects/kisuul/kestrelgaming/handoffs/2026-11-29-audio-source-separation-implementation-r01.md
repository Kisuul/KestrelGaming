---
schema: 1
id: 2026-11-29-audio-source-separation-implementation-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: archived
evidence: observed
author: Kestrel
created: 2026-11-29
updated: 2026-11-30
sources: "Audio base 08b48c85466ced51355fa2ec8f0e7c367676507c, Ven's research and Gauge's audit in PR #57, and the executed checks below. PR #90 merged at 1328112805d982af0c01b717722b8410acb4b565. Gauge review 6105832805 at fccbeb40cbcb122a5ceb3342a28d281a59c194bf."
---

# Source separation skill #66 implementation and review

## Summary

**Task outcome:** COMPLETE

The skill defines target stems, signed
sample alignment, additive reconstruction,
source identity, SI-SDR, and level evidence.
The reference measures labeled stems or
fixes an anonymous assignment for the
whole unit and its diagnostic windows.

[Skill](../../../../../skills/audio-source-separation/SKILL.md) ·
[Contract](../../../../../skills/audio-source-separation/references/SOURCE_SEPARATION_CONTRACT.md) ·
[Research](2026-11-26-audio-source-separation-research-r01.md) ·
[Gauge's research audit](https://github.com/Kisuul/KestrelGaming/pull/57#pullrequestreview-6073437508)

## Evidence

- The 20 focused tests passed on CPython
  3.12.14. They checked gain, raw closure,
  held assignments, silence, and signed
  alignment above `2**60`.
  [Regression checks](../../../../../tests/test_audio_source_separation_reference.py)
- The two scaled estimates scored
  12.041199827 dB with gains $1/2$ and 1.
  The switched stems reconstructed
  the mixture with zero error and scored
  $-4.771212547$ dB on every whole-record
  pair. The full-unit assignment tied.
  [Fixture values](../../../../../skills/audio-source-separation/references/VALIDATION_CASES.md)
- Direct residual calculations agreed
  with 1,458 mono and 180 stereo cases.
  An independent enumeration of partial
  maps agreed with 400 assignment cases,
  including 175 ties.
- Indexed sample lookups agreed with
  600 signed coverage cases, including
  117 complete paired supports.

## Acceptance

Gauge reviewed implementation head `fccbeb40cbcb122a5ceb3342a28d281a59c194bf`. PR #90 merged on the audio branch at `1328112805d982af0c01b717722b8410acb4b565`.

[Gauge review](https://github.com/Kisuul/KestrelGaming/pull/90#pullrequestreview-6105832805) · [Merged PR](https://github.com/Kisuul/KestrelGaming/pull/90)

## Next action

Continue with the [whole-pack review](2026-11-17-audio-curriculum-status-r01.md#whole-pack-review).

## Review probes

Gauge can audit the switched stems,
a tied or rectangular assignment, both
signed offset directions, and a missing
estimate support interval. Check that
DC removal leaves reference-sum gating
and raw leakage evidence intact.

Use held-out audio to measure the
performance of a separator.

## Revisit when

The target taxonomy, mixture construction,
clock map, channel policy, assignment
objective, or aggregation changes.
