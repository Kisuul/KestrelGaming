---
name: audio-codec-artifacts
description: Diagnose audio codec artifacts with presentation timing, aligned PCM residuals, transient windows, and band power. Use when decoded length differs, an attack moves or spreads, or a lossy output sounds different from its source.
---

# Audio codec artifacts

Check presentation trim before using
[cross-correlation](../audio-cross-correlation/SKILL.md) to measure
residual lag. Use [dropout detection](../audio-dropout-detection/SKILL.md)
if source intervals may be missing or concealed in playback.

1. **Fix the comparison domain.** Record the source, units,
   channels, codec, container, encoder and decoder settings,
   internal PCM format, and packet handling. Identify the
   intended presentation interval and the frames the decoder
   returned. Apply the remaining trim.
   [Presentation timing](references/CODEC_ARTIFACTS_CONTRACT.md#presentation-timing)
2. **Verify the alignment.** Map both captures to one clock.
   Check a known signed offset and two distinct markers.
   Investigate tied lags and changing delay. Pair only the
   common valid frames and retain the excluded support.
   [Alignment and support](references/CODEC_ARTIFACTS_CONTRACT.md#alignment-and-support)
3. **Measure the suspected change.** Compare signed peaks and
   residual mean-square on complete paired windows. Measure
   before and after an attack. Use the same PSD window and
   bin rule for paired band powers.
   [Residual and peak evidence](references/CODEC_ARTIFACTS_CONTRACT.md#residual-and-peak-evidence) ·
   [Band evidence](references/CODEC_ARTIFACTS_CONTRACT.md#band-evidence)
4. **Check the responsible stage.** Run a lossless or shifted
   PCM control. Change one encoder setting per trial. Inspect
   source and transport evidence when clipping, loss, or
   concealment is possible. Use controlled listening for
   audibility and quality claims.
   [Frozen fixtures](../../tests/fixtures/AUDIO_CODEC_ARTIFACTS_GOLDENS.md)

Use the [offline reference](scripts/reference_codec_artifacts.py)
with declared presentation metadata and aligned-clock PCM.
Report the compared support and the evidence for attribution.
