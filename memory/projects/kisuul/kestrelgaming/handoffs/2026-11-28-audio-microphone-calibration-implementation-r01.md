---
schema: 1
id: 2026-11-28-audio-microphone-calibration-implementation-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: archived
evidence: observed
author: Kestrel
created: 2026-11-28
updated: 2026-11-28
sources: "Audio base at b6f44668a122daa267e2153b320567f9a8e10372, Skill 53 research in merged PR #56, executed checks, and Gauge finding G53-F01 on PR #77. Gauge reviewed 95451cf55ac794a927da471441b47f3036ad55ec. PR #77 merged at ba5f1d784edfc8203322c0625cdbff2aa8a80744."
---

# Microphone calibration skill #53 implementation and review

## Summary

**Task outcome:** COMPLETE

Skill #53 merged in [PR #77](https://github.com/Kisuul/KestrelGaming/pull/77) at `ba5f1d7`.
Gauge gave technical GO at `95451cf`.
[Gauge review](https://github.com/Kisuul/KestrelGaming/pull/77#pullrequestreview-6100983758)

The reference binds a qualified calibrator reading to one
microphone channel, input path, gain, and capture epoch.
It preserves sample positions in the pressure output for
SPL metering. Response curves carry a field, sign, and
correction identity. Drift checks normalize against the
applied stimulus and report both observation intervals.
[Skill](../../../../../skills/audio-microphone-calibration/SKILL.md) ·
[Contract](../../../../../skills/audio-microphone-calibration/references/MICROPHONE_CALIBRATION_CONTRACT.md) ·
[Research](2026-11-26-audio-microphone-calibration-research-r01.md)

## Evidence

- The original 29 focused tests cover acquisition qualification,
  gain reuse, channel selection, gaps, drift, response
  correction, and shared uncertainty. They caught all
  11 deliberately introduced faults.
  [Fixture values](../../../../../tests/fixtures/AUDIO_MICROPHONE_CALIBRATION_GOLDENS.md) ·
  [Executable checks](../../../../../tests/test_audio_microphone_calibration_reference.py)
- Independent decimal and covariance calculations matched
  640 scales, 640 drift comparisons, 1,280 response points,
  and 384 uncertainty budgets. The maximum relative scale
  or response difference was below `2.45e-15`.
- Independent checks reproduced 192 pressure spans in
  2,069 callbacks with rational rates and large origins.
  The SPL reference measured 82.05880017344 dB across four
  pressure blocks with full coverage. It reported four
  observed frames of eight in the gap fixture.
- The 997.25 Hz fixture gives 0.05 RMS under the tone fit.
  The rectangular bin-21 estimate is about 0.03501686722 RMS.
  Using that bin for calibration raises the resulting scale
  by 3.09385429819 dB.

## Response interpolation correction

Gauge found that separate binary64 conversions of tiny
logarithmic distances can erase their ratio. An arithmetic
replay at a relative gap of $2^{-1073}$ reproduced 0 dB
at the midpoint of the forward 0 to 6 dB curve. The
corrected blend retains the exact relative spacing for
tiny gaps and returns −3 dB at that midpoint.
[Finding G53-F01](https://github.com/Kisuul/KestrelGaming/pull/77#pullrequestreview-6100950248)

The two added tests cover the quarter points for both
sign conventions and a very small distance to either
knot of a wider interval.
[Field response fixtures](../../../../../tests/fixtures/AUDIO_MICROPHONE_CALIBRATION_GOLDENS.md#field-response)

## Next action

Use the [current curriculum ledger](2026-11-17-audio-curriculum-status-r01.md) for the next module.

### Review plan at submission

Check that the 94.100 dB fixture uses the effective level.
Apply the old scale after a gain change and verify the path
rejects it. Compare the forward and inverse field curves
at their endpoints and log-frequency midpoint. Replay the
tiny-spacing fixtures and check both correction signs. Check the
nonzero field offset at the anchor and the repeated
correction ID. Review the drift and shared-source budgets
with both coefficient signs.

## Revisit when

The microphone, adapter, gain, capture format, field,
orientation, response profile, or reference conditions change.
