---
name: audio-microphone-calibration
description: Calibrate a microphone and recording tap to sound pressure. Use to qualify a calibrator tone, apply pascals per tap unit, check gain drift, interpret field response, or report calibration uncertainty.
---

# Audio microphone calibration

After you verify the pressure conversion, use
[SPL metering](../audio-spl-metering/SKILL.md) for weighted levels.
Use [measurement uncertainty](../audio-measurement-uncertainty/SKILL.md)
to carry calibration and gain terms into a reported result.

1. **Identify the path and reference.** Record the microphone,
   channel, tap, gain, sample grid, processing, and input units.
   Use the calibrator certificate and the conditions for the
   adapter, microphone, and target field. Record corrections
   already applied by the instrument.
   [Path and reference](references/MICROPHONE_CALIBRATION_CONTRACT.md#path-and-reference)
2. **Qualify the calibrator tone.** Use complete, settled data
   at fixed gain. Check the seal and overload. Measure the
   fundamental RMS at the stated frequency. Retain the method,
   residual, and the result of a reseating check when used.
   [Tone measurement](references/MICROPHONE_CALIBRATION_CONTRACT.md#tone-measurement)
3. **Convert pressure and check drift.** Apply the scale to
   the matching channel and qualified frequency support.
   Retain exact sample positions and the calibration ID.
   Compare before and after checks relative to their applied
   reference levels. Use a declared drift limit.
   [Scalar conversion and drift](references/MICROPHONE_CALIBRATION_CONTRACT.md#scalar-conversion-and-drift)
4. **Apply the field response and report uncertainty.** Check
   incidence, band, anchor, and correction direction. Apply
   each correction once. Keep shared sources in the uncertainty
   model. Record the basis of any expanded uncertainty.
   [Response correction](references/MICROPHONE_CALIBRATION_CONTRACT.md#response-correction) ·
   [Uncertainty](references/MICROPHONE_CALIBRATION_CONTRACT.md#uncertainty)

Use the [offline reference](scripts/reference_microphone_calibration.py)
and [frozen fixtures](../../tests/fixtures/AUDIO_MICROPHONE_CALIBRATION_GOLDENS.md)
to check scale, applicability, and the pressure handoff to the SPL meter.
