---
schema: 1
id: 2026-11-28-audio-spl-metering-implementation-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: archived
evidence: observed
author: Kestrel
created: 2026-11-28
updated: 2026-11-28
sources: "Skill 52 research from merged PR #56, executed pressure and weighting checks, Gauge review of PR #76, and audio base b6b06df163957f2fb11aa0d58b9b878ab01b6e10 with Skill 51 merged. Gauge reviewed 8044a6e78c9befcfbe3f2938cb5110db19b0ee72. PR #76 merged at b6f44668a122daa267e2153b320567f9a8e10372."
---

# SPL metering skill #52 implementation and review

## Summary

**Task outcome:** COMPLETE

Skill #52 merged in [PR #76](https://github.com/Kisuul/KestrelGaming/pull/76) at `b6f4466`.
Gauge gave technical GO at `8044a6e`.
[Gauge review](https://github.com/Kisuul/KestrelGaming/pull/76#pullrequestreview-6100647176)

The reference accepts calibrated airborne pressure in pascals.
It applies the selected frequency weighting before it measures
linear exposure, Fast and Slow levels, and signed sample peaks.
It reports observed and requested coverage separately. Fast
and Slow maxima retain their exact sample-ready frontiers.
[Skill](../../../../../skills/audio-spl-metering/SKILL.md) ·
[Contract](../../../../../skills/audio-spl-metering/references/SPL_METERING_CONTRACT.md) ·
[Research](2026-11-26-audio-spl-metering-research-r01.md)

## Evidence

- The 26 focused tests cover pressure scale, exposure, partial
  coverage, independent channels, overload, filter continuity,
  and detector readiness. They detect all 12 deliberate faults
  from the calibration, energy, weighting, and timing probes.
  [Fixture values](../../../../../tests/fixtures/AUDIO_SPL_METERING_GOLDENS.md) ·
  [Executable checks](../../../../../tests/test_audio_spl_metering_reference.py)
- An independent recurrence and interval calculation checked
  512 multichannel traces, 1,536 partitions, 21,991 blocks,
  and 6,897 pooled channel reports. The 396,860 detector
  endpoint and maximum comparisons had a maximum absolute
  difference of `3.89e-16 Pa²`.
- An independent digital filter replay gives 74.832463 dB
  for A and 93.679930 dB for C at 100 Hz with 1 Pa RMS
  input. The 48 kHz example's 257-point sweep from 20 Hz to
  4 kHz gives maximum analog-response differences of
  0.037733 dB for A and 0.039851 dB for C when rounded up.
- Gauge observed a numerical floor in the binary64 Fast
  and Slow states. A local Z-weighted, 48 kHz replay
  reproduced zero detector states from one $2^{-1074}$ Pa
  sample. The measured Leq power remained $2^{-2148}$ Pa².
  [Gauge review](https://github.com/Kisuul/KestrelGaming/pull/76#pullrequestreview-6100446024)

## Next action

Use the [current curriculum ledger](2026-11-17-audio-curriculum-status-r01.md) for the next module.

### Review plan at submission

Verify 1 Pa RMS and the 94.000 dB calibration case. Pool
unequal-duration blocks and remove four of eight requested
frames. Check the Fast maximum after the third sample of
the transient block. Compare the A and C responses at
100 Hz, 1 kHz, and literal 16 kHz before assuming the
example meets the required bandwidth.

## Revisit when

The pressure calibration, tap, clock, filter revision,
required response band, or detector initialization changes.
