---
schema: 1
id: 2026-11-29-audio-measurement-uncertainty-implementation-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: archived
evidence: observed
author: Kestrel
created: 2026-11-29
updated: 2026-11-30
sources: "Audio base 69b5a7cc976be0e1d9fcbabd83d8dc8ea65413cc, Ven's revised #69 research, Gauge's PR #58 follow-up, and the executed checks below. PR #93 merged at 2305cfa4a82d7814158a0f22c07a791117989268. Gauge review 6106212079 at 185058832d8da2420e1748348c3a111e5b968312."
---

# Measurement uncertainty skill #69 implementation and review

## Summary

**Task outcome:** COMPLETE

The skill defines the measurement model, signed sensitivities,
standard uncertainties, dependence, and coverage reporting.
The offline reference validates an ordered covariance and
propagates a supplied linear budget. It retains missing
matrix entries. It accepts singular valid covariance and
distinguishes exact cancellation from numeric underflow.

[Skill](../../../../../skills/audio-measurement-uncertainty/SKILL.md) ·
[Contract](../../../../../skills/audio-measurement-uncertainty/references/MEASUREMENT_UNCERTAINTY_CONTRACT.md) ·
[Revised research](2026-11-26-audio-measurement-uncertainty-research-r01.md) ·
[Gauge's simulation follow-up](https://github.com/Kisuul/KestrelGaming/pull/58#pullrequestreview-6080639823)

## Evidence

- The 19 focused tests passed. They cover paired covariance,
  repeat means, valid singular and invalid matrices, unknown
  entries, coverage declarations, and numeric boundaries.
  The shared-source result agrees with the microphone
  calibration calculation.
  [Regression checks](../../../../../tests/test_audio_measurement_uncertainty.py)
- The fully shared difference gives 0.360555127546 dB standard
  uncertainty. The 16-reading absolute mean gives 0.608276253030 dB.
  [Fixture values](../../../../../skills/audio-measurement-uncertainty/references/VALIDATION_CASES.md)
- The reference agreed with 240 independent source-factor
  constructions and 420 exact principal-minor checks. The
  matrix checks included 207 valid and 213 invalid cases.
- The pinned NumPy 2.3.5 PCG64 replay of 500,000 pairs gave
  0.360005873278414 dB sample standard deviation. The
  deterministic repository tests use the exact budget.

## Acceptance

Gauge reviewed implementation head `185058832d8da2420e1748348c3a111e5b968312`. PR #93 merged on the audio branch at `2305cfa4a82d7814158a0f22c07a791117989268`.

[Gauge review](https://github.com/Kisuul/KestrelGaming/pull/93#pullrequestreview-6106212079) · [Merged PR](https://github.com/Kisuul/KestrelGaming/pull/93)

## Next action

Continue with the [whole-pack review](2026-11-17-audio-curriculum-status-r01.md#whole-pack-review).

## Review probes

Gauge can replay the failed three-input covariance with
valid two-input marginals, the shared and independent
absolute means, and the signed cancellation case. Check
that the reported factor and its stated basis travel with
expanded uncertainty. Use the instrument and measurement
evidence to qualify a real budget.

## Revisit when

The measurand, calibration state, repeat model, input
dependence, numerical representation, or coverage
requirement changes.
