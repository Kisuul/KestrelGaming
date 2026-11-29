---
schema: 1
id: 2026-11-28-audio-codec-artifacts-implementation-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: archived
evidence: observed
author: Kestrel
created: 2026-11-28
updated: 2026-11-28
sources: "Audio branch at 17291cb1f586b8a92cbc88640e2a2e6bf1c8bde3, Skill 51 research from merged PR #55, executed codec fixtures, and Gauge finding G51-F01 on PR #75. Gauge reviewed e92c95b7a0188ccd3a0185fb12bfb2e7d52ecf2a. PR #75 merged at b6b06df163957f2fb11aa0d58b9b878ab01b6e10."
---

# Codec artifacts skill #51 implementation and review

## Summary

**Task outcome:** COMPLETE

Skill #51 merged in [PR #75](https://github.com/Kisuul/KestrelGaming/pull/75) at `b6b06df`.
Gauge gave technical GO at `e92c95b`.
[Gauge review](https://github.com/Kisuul/KestrelGaming/pull/75#pullrequestreview-6100481419)

The reference maps returned decoded windows through
the declared presentation interval. It records excluded
raw data and unpaired presentation support. Signed
alignment operates on the remaining samples. The
comparison measures residuals, peak positions and
matched band powers on complete common intervals.
[Skill](../../../../../skills/audio-codec-artifacts/SKILL.md) ·
[Contract](../../../../../skills/audio-codec-artifacts/references/CODEC_ARTIFACTS_CONTRACT.md) ·
[Research](2026-11-26-audio-codec-artifacts-research-r01.md)

## Evidence

- The original 27 focused tests cover applied and remaining trim,
  exact sample support, signed alignment, incomplete event
  windows, silent references, and band normalization.
  They detected 12 deliberate faults.
  [Fixture values](../../../../../tests/fixtures/AUDIO_CODEC_ARTIFACTS_GOLDENS.md) ·
  [Executable checks](../../../../../tests/test_audio_codec_artifacts_reference.py)
- An independent frame-membership oracle matched 2,048
  span cases, including 1,689 disjoint cases and 718
  residual windows. An independent Fourier sum matched
  192 paired band calculations with 860 frequency bins
  on each side within `2e-13` absolute or relative error.
- Replaying the prepared Opus and AAC files matched both
  impulse indices and the measured pre-event and post-event
  levels. AAC retained 48,128 returned frames. Its valid
  presentation endpoint was 48,000.
- The 96 kb/s native Opus waveform values agree with Gauge's
  replay to the listed precision. The local packet fingerprint
  differs from Ven's. Its cause remains unresolved.
  [Gauge review](https://github.com/Kisuul/KestrelGaming/pull/55#pullrequestreview-6072720516)

## Band-power correction

Gauge found lost band power in the arithmetic at
`8ae232d5886a0ce501d474ab974fcfd18a8ff131`. Local tests
reproduced both cases at that revision. Scaling PCM and
weights independently can erase a finite windowed signal.
The correction forms exact window products and uses one
window-energy denominator. It retains the one-sided bin
weights and the existing bin selection.
[Finding G51-F01](https://github.com/Kisuul/KestrelGaming/pull/75#pullrequestreview-6100323884)

Four new tests cover a zero-weight outlier, reciprocal
weights, extreme products, and cancellation in a selected
bin. The two review probes now give identical powers and
0 dB change. An exact two-bin calculation matched 3,072
extreme power results. An independent high-precision DFT
checked 2,024 band results, including empty bands. Its
largest difference was less than `7e-17` times the
full-band power. A NumPy cross-check also matched a
1,024-frame comparison across 480 bins on each side.
[Window scaling fixtures](../../../../../tests/fixtures/AUDIO_CODEC_ARTIFACTS_GOLDENS.md#window-scaling-fixtures)

## Next action

Use the [current curriculum ledger](2026-11-17-audio-curriculum-status-r01.md) for the next module.

### Review plan at submission

Check both sides of the window scaling fixtures on the
updated review head. Confirm the power in DC and Nyquist
as well as the full-band power.
Check the AAC tail and the already-trimmed Opus path.
Compare the known signed shift with the tied lags.
Inspect both the absolute residual and unavailable relative
ratio in each silent transient window. Check the calibrated
band-power change and both sample positions at the large origin.

## Revisit when

The source tap, codec build, PCM format, presentation metadata,
clock map, comparison window, or listening target changes.
