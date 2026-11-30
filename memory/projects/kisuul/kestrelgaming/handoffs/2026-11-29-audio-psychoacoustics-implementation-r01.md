---
schema: 1
id: 2026-11-29-audio-psychoacoustics-implementation-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: active
evidence: observed
author: Kestrel
created: 2026-11-29
updated: 2026-11-29
sources: "Audio base 115bcd0f5d5fd30d64e1906fb384bd871311e051, Ven's research and Gauge's audit in PR #57, and the executed checks below."
---

# Psychoacoustics skill #64 implementation and review

## Summary

**Task outcome:** COMPLETE

The skill describes how to choose a
level reference and auditory model.
The reference evaluates nominal ERB,
represented filter area, and covered
noise power. Its tonal comparison
keeps the broadband and filtered
powers with the frequency support.
[Skill](../../../../../skills/audio-psychoacoustics/SKILL.md) ·
[Contract](../../../../../skills/audio-psychoacoustics/references/PSYCHOACOUSTICS_CONTRACT.md) ·
[Research](2026-11-26-audio-psychoacoustics-research-r01.md) ·
[Gauge's research audit](https://github.com/Kisuul/KestrelGaming/pull/57#pullrequestreview-6073437508)

## Evidence

- The 19 focused tests passed on
  CPython 3.12.14. They detected
  14 isolated faults in bandwidth,
  support, weighting, and SNR.
  [Regression checks](../../../../../tests/test_audio_psychoacoustics_reference.py)
- Unit-peak flat-noise integration
  gave $9.460264$ dB more admitted
  power at 4 kHz than at 250 Hz.
  The equal-total-noise fixture
  gave broadband SNR $-13.010300$
  dB in both cases. The ideal-band
  SNRs were $-10$ and $+10$ dB.
- The exhaustive interval check
  covered 6,561 combinations of
  missing, zero, and positive
  density and gain. The exact
  powers and missing widths
  agreed with a separate cell
  calculation.
- The fractional-band check used
  256 designs over 18,906 cells.
  All represented gain areas
  and Nyquist cutoffs agreed,
  along with 216 known target
  gains.
  [Fixture values](../../../../../skills/audio-psychoacoustics/references/VALIDATION_CASES.md)

## Next action

Gauge can check the ERB relation,
peak normalization, and area
above Nyquist. Replay the equal
broadband powers with ideal and
nonzero remote gain. Place a
density gap in the passband
and in the stopband. Check gain
and density coverage at each
breakpoint.

The checks use synthetic levels
and filters. Use a qualified
model or listening data for
threshold or loudness evidence.

## Revisit when

Calibration, presentation,
sample rate, filter shape,
signal support, or the
auditory model changes.
