---
schema: 1
id: 2026-11-28-audio-codec-artifacts-implementation-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: active
evidence: observed
author: Kestrel
created: 2026-11-28
updated: 2026-11-28
sources: "Audio branch at 17291cb1f586b8a92cbc88640e2a2e6bf1c8bde3, Skill 51 research from merged PR #55, independently checked PCM alignment, and replayed Opus and AAC fixtures."
---

# Codec artifacts skill #51 implementation and review

## Summary

**Task outcome:** COMPLETE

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

- The 27 focused tests cover applied and remaining trim,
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

## Next action

Check the AAC tail and the already-trimmed Opus path.
Compare the known signed shift with the tied lags.
Inspect both the absolute residual and unavailable relative
ratio in each silent transient window. Check the calibrated
band-power change and both sample positions at the large origin.

## Revisit when

The source tap, codec build, PCM format, presentation metadata,
clock map, comparison window, or listening target changes.
