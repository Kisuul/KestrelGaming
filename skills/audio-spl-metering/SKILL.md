---
name: audio-spl-metering
description: Measure airborne sound pressure levels from calibrated pressure. Use for A, C, or Z weighting, equivalent continuous level, Fast and Slow levels, time-weighted maxima, sample peaks, and coverage checks.
---

# Audio SPL metering

Use [microphone calibration](../audio-microphone-calibration/SKILL.md)
when the tap-to-pascal conversion needs evidence. Use
[measurement uncertainty](../audio-measurement-uncertainty/SKILL.md)
when the result needs a calibration and repeatability budget.

1. **Establish calibrated pressure.** Identify the microphone,
   gain, tap, channel, clock, and calibration record. Convert
   samples to pascals. Use the airborne reference of 20 µPa.
   Check acquisition overload and the measured level range.
   [Pressure calibration](references/SPL_METERING_CONTRACT.md#pressure-calibration)
2. **Verify frequency weighting.** Apply A, C, or Z to pressure
   before squaring. Record the filter revision, rate, checked
   band, and warm-up. Check response away from the calibration
   frequency and retain state across contiguous blocks.
   [Frequency weighting](references/SPL_METERING_CONTRACT.md#frequency-weighting)
3. **Measure Leq and coverage.** Integrate squared pressure over
   the requested support. Pool compatible intervals by duration.
   Report observed and requested time when coverage is partial.
   Preserve measured silence and unavailable support.
   [Equivalent continuous level](references/SPL_METERING_CONTRACT.md#equivalent-continuous-level)
4. **Measure temporally weighted levels.** Track independent
   Fast and Slow states. Find maxima over the declared interval
   at sample resolution. Label the weighted sample peak and its
   index. Check reset and warm-up behavior.
   [Time weighting and maxima](references/SPL_METERING_CONTRACT.md#time-weighting-and-maxima)

Use the [offline reference](scripts/reference_spl_metering.py)
and [frozen fixtures](../../tests/fixtures/AUDIO_SPL_METERING_GOLDENS.md)
to verify pressure scale, timing, coverage, and weighting.
