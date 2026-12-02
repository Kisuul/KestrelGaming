---
name: audio-visualization-integrity
description: Preserve audio measurement meaning in waveform, spectrum, and spectrogram displays. Use for viewport decimation, extrema and gap handling, sample-accurate cursors and exports, band power, and spectral rebinning.
---

# Audio visualization integrity

Use [dropout detection](../audio-dropout-detection/SKILL.md) when
source coverage or playout fill is uncertain. Use
[color scale design](../audio-color-scale-design/SKILL.md) when the
palette makes gaps, floors, or other data states hard to distinguish.

1. **Identify the measurement.** Keep
   the source tap, clock, channels,
   units, statistic, and validity with
   the display data.
   [Display evidence](references/VISUALIZATION_INTEGRITY_CONTRACT.md#display-evidence)
2. **Map the waveform.** Assign each
   column a sample interval. Retain
   the extrema and valid runs. Split
   a connected trace at each gap.
   [Waveform projection](references/VISUALIZATION_INTEGRITY_CONTRACT.md#waveform-projection)
3. **Aggregate the spectrum.** Weight
   density by overlap in hertz.
   Report covered width and the
   linear statistic. Convert to dB
   after aggregation.
   [Spectral projection](references/VISUALIZATION_INTEGRITY_CONTRACT.md#spectral-projection)
4. **Verify the display and export.**
   Check cursor coordinates, gaps,
   and values after resize. Compare
   raw and reduced paths on the
   target renderer when claiming
   pixel equivalence.
   [Verification](references/VISUALIZATION_INTEGRITY_CONTRACT.md#verification)

[Validation cases](references/VALIDATION_CASES.md) ·
[Offline reference](references/VISUALIZATION_INTEGRITY_CONTRACT.md#offline-reference)
