---
name: audio-impulse-response
description: Measure an audio path's impulse response from a known impulse or paired excitation and capture. Use for linear deconvolution, sweep response support, excitation nulls, and first-arrival and peak timing.
---

# Audio impulse response

Use [test signals](../audio-test-signals/SKILL.md) to construct a known
excitation. Use [room acoustics](../audio-room-acoustics/SKILL.md) when
a qualified response feeds a decay or early-energy measurement.

1. **Name the measurement path.** Record both taps,
   the selected channels, and their scale and units.
   Establish a common sample grid. Keep the original
   sample intervals and any timing correction.
   [Path and support](references/IMPULSE_RESPONSE_CONTRACT.md#path-and-support)
2. **Acquire the required output.** Declare the causal
   response interval. Keep the guards and the measured
   tail. If required samples are missing, report
   incomplete capture. Use a transform long enough
   for the complete linear convolution.
   [Capture requirements](references/IMPULSE_RESPONSE_CONTRACT.md#path-and-support)
3. **Choose the inverse.** Divide by the amplitude of
   a known impulse. For paired signals, qualify the
   excitation on the same grid before division. Keep
   the valid-bin mask, any regularization, and the
   uncropped inverse.
   [Inverse and excitation](references/IMPULSE_RESPONSE_CONTRACT.md#inverse-and-excitation)
4. **Report arrivals and check the model.** State the
   search interval and threshold. Compare the first
   qualifying arrival with the largest signed tap by
   magnitude. Verify the residual by linear
   convolution on the observed support.
   [Timing and residual](references/IMPULSE_RESPONSE_CONTRACT.md#timing-and-residual) ·
   [Fixture values](references/VALIDATION_CASES.md)

Use `audio-test-signals` to design the stimulus. Use
`audio-transfer-response` for paired Welch estimates.
Use `audio-group-delay` for the sampled phase slope.
[Optional offline reference](scripts/reference_impulse_response.py)
