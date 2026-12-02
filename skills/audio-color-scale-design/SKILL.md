---
name: audio-color-scale-design
description: Design traceable color scales for audio levels, signed differences, phase, and data states. Use for spectrogram palettes, comparison ranges, clipping and floor labels, cyclic seams, and legend or mark contrast.
---

# Audio color scale design

If gaps, extrema, or measured band power change during zoom, check
[visualization integrity](../audio-visualization-integrity/SKILL.md)
before adjusting the palette.

1. **Identify the quantity.** Record the
   statistic, unit, reference, and source
   support. Preserve the analysis value
   and its validity after color mapping.
   [Measurement evidence](references/COLOR_SCALE_DESIGN_CONTRACT.md#measurement-evidence)
2. **Set the range.** Share a reference,
   range, and palette for absolute
   comparisons. Label adaptive limits
   and mark clipped and unavailable values.
   [Range and state](references/COLOR_SCALE_DESIGN_CONTRACT.md#range-and-state)
3. **Choose the palette.** Use a sequential
   ramp for magnitude, a neutral center
   for sign, a continuous seam for phase,
   and stable assignments for classes.
   [Palette mapping](references/COLOR_SCALE_DESIGN_CONTRACT.md#palette-mapping)
4. **Verify the display.** Replay the
   boundary cases. Check the actual legend,
   state cues, and adjacent colors in each
   supported theme. Compare contrast before
   rounding the ratio.
   [Rendered contrast](references/COLOR_SCALE_DESIGN_CONTRACT.md#rendered-contrast)

[Validation cases](references/VALIDATION_CASES.md) ·
[Offline reference](references/COLOR_SCALE_DESIGN_CONTRACT.md#offline-reference)
