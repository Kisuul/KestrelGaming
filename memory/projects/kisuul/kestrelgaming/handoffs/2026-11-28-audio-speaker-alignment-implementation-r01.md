---
schema: 1
id: 2026-11-28-audio-speaker-alignment-implementation-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: active
evidence: observed
author: Kestrel
created: 2026-11-28
updated: 2026-11-28
sources: "Audio base at ba0bff0217e4aed4b4ecba0697782da7548bbace, Ven's research and Gauge's research review in PR #56, and the executed checks below."
---

# Speaker alignment skill #56 implementation and review

## Summary

**Task outcome:** COMPLETE

The skill compares measured crossover paths at a
fixed gain pair. The offline reference restores
the shared timing, predicts the complex sum, and
uses the weakest qualified bin at the required
positions to compare delay and polarity. It also
compares the prediction with a measured combined
response on the same reference.
[Skill](../../../../../skills/audio-speaker-alignment/SKILL.md) ·
[Contract](../../../../../skills/audio-speaker-alignment/references/SPEAKER_ALIGNMENT_CONTRACT.md) ·
[Research](2026-11-26-audio-speaker-alignment-research-r01.md)

## Evidence

- CPython 3.12.14 passed 22 focused tests and all
  1,503 repository tests. The focused checks
  include a single-frequency tie, two positions,
  exact frame windows, incomplete support, and
  signed complex residuals.
  [Fixture values](../../../../../skills/audio-speaker-alignment/references/VALIDATION_CASES.md) ·
  [Executable checks](../../../../../tests/test_audio_speaker_alignment_reference.py)
- Independent NumPy 2.3.5 complex exponentials
  agreed on 128 seeded two-position comparisons.
  The replay checked 8,960 complex sums, 896
  candidate scores, and 1,280 residuals. Maximum
  absolute differences were $9.26\times10^{-15}$
  for a sum, $1.55\times10^{-15}$ for a bin power
  fraction, and $9.08\times10^{-15}$ for a residual.
- A 960-point FFT of the time-domain sum of unit
  taps at frames 0 and 240 gave a zero 100 Hz bin.
  This independently reproduced the three
  original-polarity bins from the branch spectra.
- The focused tests detected 14 isolated faults.
  These include using the best bin for the score,
  allowing incomplete support, using length as
  evidence of window coverage, losing the stored
  advance, and reversing the residual.

## Next action

Gauge can compare the 100 Hz tie with the ranking
over 50, 100, and 150 Hz. Reproduce the 240-frame
setting for the two positions with 192- and
288-frame arrivals. Check that the raw reference
anchor locates the half-open window, that a
stored advance is restored once, and that
the complete null remains valid when a
different required bin is unavailable.

Review and owner acceptance proceed through
the child PR for this skill.

## Revisit when

The crossover, receiver positions, gain setup,
timing reference, response support, or control
budget changes.
