---
schema: 1
id: 2026-11-28-audio-spatial-localization-implementation-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: active
evidence: observed
author: Kestrel
created: 2026-11-28
updated: 2026-11-28
sources: "Audio base at 5558245c300d624b75f42ba5ae004927e38160b6, Ven's research and Gauge's research review in PR #56, and the executed checks below."
---

# Spatial localization skill #57 implementation and review

## Summary

**Task outcome:** COMPLETE

The skill fits one source in a declared plane
to signed delays on required receiver pairs.
The offline reference reuses clocked linear
correlation. It preserves corrected lag
hypotheses, physical bounds, and the fit on
each pair. It reports all supported
candidates on the supplied grid.
[Skill](../../../../../skills/audio-spatial-localization/SKILL.md) ·
[Contract](../../../../../skills/audio-spatial-localization/references/SPATIAL_LOCALIZATION_CONTRACT.md) ·
[Research](2026-11-26-audio-spatial-localization-research-r01.md)

## Evidence

- CPython 3.12.14 passed all 1,519 repository
  tests, including 16 focused tests.
  The focused checks cover both lag signs, physical
  and residual endpoints, fractional
  calibration, five equal periodic lags,
  and mirror positions with and without
  the third microphone.
  [Fixture values](../../../../../skills/audio-spatial-localization/references/VALIDATION_CASES.md) ·
  [Executable checks](../../../../../tests/test_audio_spatial_localization_reference.py)
- Independent NumPy 2.3.5 dot products and
  geometry agreed on 96 synthetic captures.
  The replay checked 14,245 lag rows,
  288 hypotheses, 672 candidate decisions,
  and 2,016 modeled pair residuals. The
  largest absolute difference in modeled
  delay was $6.39\times10^{-14}$ samples.
- A 115-digit decimal comparison agreed on
  2,048 radical comparisons. An exact
  rational sweep checked 512 equalities,
  1,024 neighboring tolerance probes,
  and 1,024 physical lag ranges.
- The focused tests detected 15 isolated
  faults. These include a reversed sign,
  rounded lag bounds, dropped hypotheses,
  incomplete pair support, and use of
  local lag as clock delay.

## Next action

Gauge can reverse the calibrated pair
order and check the raw and corrected
bounds. Test an exact 24-sample endpoint
and a smaller spacing. Replay the guarded
4 kHz fixture and keep all five equal
lags. Use the third microphone to resolve
the mirror fixture. Remove that channel
and check the retained pair diagnostics.
Check a small nonzero residual when the
displayed model delay rounds to the
observed lag.

Review and owner acceptance proceed
through the child PR for this skill.

## Revisit when

The array geometry, clock or latency
calibration, sound speed, pair support,
search region, or uncertainty changes.
