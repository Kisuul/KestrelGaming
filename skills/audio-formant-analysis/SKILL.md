---
name: audio-formant-analysis
description: Estimate and check formant candidates from the short-time speech envelope. Use for LPC settings, pole frequency and damping bandwidth, resonance tracking, and frames with weak or sparse excitation.
---

# Formant analysis

1. **Define the frame.** Record
   the channel, clock, fit rate,
   window, hop, and preprocessing.
   Set the LPC order and analysis
   ceiling for the signal under
   test.
   [Frame and fit](references/FORMANT_ANALYSIS_CONTRACT.md#frame-and-fit)
2. **Check the fit.** Check input
   level, usable samples, excitation,
   and estimator conditioning.
   Mark frames with insufficient
   evidence.
   [Fit qualification](references/FORMANT_ANALYSIS_CONTRACT.md#fit-qualification)
3. **Verify the poles.** Solve
   the real prediction polynomial.
   Check root residuals, the full
   reconstructed polynomial, and
   stability. Convert one root
   per conjugate pair using the
   fit rate.
   [Pole conversion](references/FORMANT_ANALYSIS_CONTRACT.md#pole-conversion)
4. **Check the envelope.** Compare
   the candidates with the full
   response and the frame spectrum.
   Record the effect of plausible
   order and ceiling changes.
   [Envelope and tracking](references/FORMANT_ANALYSIS_CONTRACT.md#envelope-and-tracking)
5. **Report the evidence.** Keep
   the frame time, candidate
   frequency, damping bandwidth,
   and reasons for exclusions.
   Keep gaps in the track when
   there is insufficient support.
   [Validation cases](references/VALIDATION_CASES.md)

Use [pitch tracking](../audio-pitch-tracking/SKILL.md)
to assess harmonic spacing.
Use [voice activity](../audio-voice-activity/SKILL.md)
to identify intervals of target speech.
[Offline reference](references/FORMANT_ANALYSIS_CONTRACT.md#offline-reference)
