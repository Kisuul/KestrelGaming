---
schema: 1
id: 2026-11-29-audio-speech-intelligibility-implementation-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: archived
evidence: observed
author: Kestrel
created: 2026-11-29
updated: 2026-11-30
sources: "Audio base bf7ad0daad0f81b5b8b3a779d3c99049f83e4b27, Ven's research and Gauge's follow-up in PR #57, and the executed checks below. PR #86 merged at d642186bf88ec02bf24467c65ab07222219784b1. Gauge review 6105236512 at f416d78b7a061fe5dd3151417939f6172984724d."
---

# Speech intelligibility skill #62 implementation and review

## Summary

**Task outcome:** COMPLETE

The skill describes listener responses,
recognizer errors, STI, and STOI in their
declared conditions. The offline reference
scores supplied tokens, checks clocked
envelope support, and evaluates a single-band
exponential energy kernel. The fixtures
label the reference and hypothesis explicitly.
[Skill](../../../../../skills/audio-speech-intelligibility/SKILL.md) ·
[Contract](../../../../../skills/audio-speech-intelligibility/references/SPEECH_INTELLIGIBILITY_CONTRACT.md) ·
[Research](2026-11-26-audio-speech-intelligibility-research-r01.md) ·
[Gauge's research follow-up](https://github.com/Kisuul/KestrelGaming/pull/57#pullrequestreview-6080613661)

## Evidence

- The 20 focused tests passed on CPython
  3.12.14 and detected 14 isolated faults.
  They cover edit count pooling, absent
  hypotheses, tied alignments, incomplete
  frame support, and finite kernel phase.
  [Regression checks](../../../../../tests/test_audio_speech_intelligibility_reference.py)
- An exhaustive alignment oracle verified
  the edit counts for 961 transcript pairs
  of length zero through four. There were
  112 pairs with multiple optimal count
  profiles. The pooled fixture gave WER
  $7/5$ with two insertions from its empty
  reference.
- An independent check covered 192
  clocked comparisons and 5,972 requested
  frame pairs. The 118 measured scores
  agreed with NumPy 2.3.5 within
  $1.2\times10^{-16}$. The remaining
  results had missing support or zero
  variance.
- Across 257 modulation comparisons, the
  maximum absolute error against a direct
  finite complex sum was $1.7\times10^{-15}$.
  The known continuous magnitude was
  $0.36969784757$. With speech to noise
  power ratio four, it fell to
  $0.29575827806$.
  [Fixture values](../../../../../skills/audio-speech-intelligibility/references/VALIDATION_CASES.md)

## Acceptance

Gauge reviewed implementation head `f416d78b7a061fe5dd3151417939f6172984724d`. PR #86 merged on the audio branch at `d642186bf88ec02bf24467c65ab07222219784b1`.

[Gauge review](https://github.com/Kisuul/KestrelGaming/pull/86#pullrequestreview-6105236512) · [Merged PR](https://github.com/Kisuul/KestrelGaming/pull/86)

## Next action

Continue with the [whole-pack review](2026-11-17-audio-curriculum-status-r01.md#whole-pack-review).

## Review probes

Gauge can reverse the two WER inputs,
repeat the tied alignment and pooled
zero-reference case, and compare a
missing hypothesis with an observed
empty hypothesis. Replay both signed
offsets at the large clock origin and
remove an interior frame. Compare the
finite kernel at DC and Nyquist.

The results use synthetic inputs. Use
observed responses for speech recovery
claims and the qualified method for
complete STI or STOI results.

## Revisit when

The speech task, language, scoring
protocol, condition, alignment, or
prediction method changes.
