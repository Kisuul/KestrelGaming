---
schema: 1
id: 2026-11-29-audio-reference-validation-implementation-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: archived
evidence: observed
author: Kestrel
created: 2026-11-29
updated: 2026-11-30
sources: "Audio base e7f4c8d19f77e560e810184b3f284cdb5e166ef0, Ven's research and Gauge's audit in PR #58, and the executed checks below. PR #92 merged at 69b5a7cc976be0e1d9fcbabd83d8dc8ea65413cc. Gauge review 6106128217 at 84eeedfcaa7b8380edca23702d0722b0ac5f5340."
---

# Reference validation skill #68 implementation and review

## Summary

**Task outcome:** COMPLETE

The skill defines evidence for audio measurement claims,
comparison on declared support, and fault isolation. The
bounded comparator checks exact fields, valid states, and
finite tolerances and reports the first divergent checkpoint.
The worked spectrum cases use the existing FFT and PSD
implementations with independent expected values.

[Skill](../../../../../skills/audio-reference-validation/SKILL.md) ·
[Contract](../../../../../skills/audio-reference-validation/references/REFERENCE_VALIDATION_CONTRACT.md) ·
[Research](2026-11-26-audio-reference-validation-research-r01.md) ·
[Gauge's research audit](https://github.com/Kisuul/KestrelGaming/pull/58#pullrequestreview-6078965990)

## Evidence

- The 19 focused tests exercised exact metadata and states,
  tolerance boundaries, even and odd transforms, and negative
  endpoints, padding, detrend, permuted-bin, and support cases.
  [Regression checks](../../../../../tests/test_audio_reference_validation.py)
- The eight-sample anchor has exact powers $[1,0,2,0,1/4]$
  and total $13/4$. With length 32 it keeps the same total.
  The incorrect padded denominator gives $13/16$. Exchanging
  bins 0 and 2 preserves the total and fails at bin 0.
  [Fixture values](../../../../../skills/audio-reference-validation/references/VALIDATION_CASES.md)
- Independent integer inequalities agreed with 1,200 finite
  comparator results. A local cross-check covered 96 rectangular
  PSD evaluations at several gain magnitudes and both
  transform parities. Totals agreed with exact input mean
  square and per-bin values agreed with SciPy 1.17.0 and
  NumPy 2.3.5 under the declared options.

## Acceptance

Gauge reviewed implementation head `84eeedfcaa7b8380edca23702d0722b0ac5f5340`. PR #92 merged on the audio branch at `69b5a7cc976be0e1d9fcbabd83d8dc8ea65413cc`.

[Gauge review](https://github.com/Kisuul/KestrelGaming/pull/92#pullrequestreview-6106128217) · [Merged PR](https://github.com/Kisuul/KestrelGaming/pull/92)

## Next action

Continue with the [whole-pack review](2026-11-17-audio-curriculum-status-r01.md#whole-pack-review).

## Review probes

Gauge can replay the order and tolerance checks, the odd top
bin, the padded-length denominator, and the swapped-bin case.
The EBU example records a published expectation for a separate
meter test. Use its required test conditions to collect meter
evidence.

## Revisit when

The estimator, units, spectral scaling, support policy, oracle,
numeric representation, or tested profile changes.
