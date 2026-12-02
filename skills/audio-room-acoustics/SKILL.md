---
name: audio-room-acoustics
description: Measure EDT, T20, T30, C50, C80, and D50 from a qualified band-limited room impulse response. Use for decay ranges, noise and tail checks, and energy splits at a timed cutoff.
---

# Room acoustics

Use [impulse response](../audio-impulse-response/SKILL.md) if you
need to recover the response or qualify the direct arrival before
estimating room decay.

1. **Identify the measurement.** Record the source
   and receiver positions, their orientations, and
   the room condition. Keep the band, gain, and
   filter timing. Set the direct arrival on the
   original sample clock.
   [Position and observation](references/ROOM_ACOUSTICS_CONTRACT.md#position-and-observation)
2. **Qualify the tail.** Declare the integration
   end and the usable decay range. Check the noise
   in that band. Compare the result at another
   defensible tail end. Preserve the coverage
   evidence and the selected interval.
   [Tail and noise](references/ROOM_ACOUSTICS_CONTRACT.md#tail-and-noise)
3. **Fit each decay range.** Sum the squared response
   backwards. Fit the normalized levels over the
   specified range. Use observed samples at or
   around its bounds. Report the interval, residual,
   and time estimate for each qualified fit.
   [Decay fits](references/ROOM_ACOUSTICS_CONTRACT.md#decay-fits)
4. **Split early and late energy.** Use 50 ms for C50
   and D50. Use 80 ms for C80. Put a sample at the
   cutoff in the late interval. Require coverage
   through the usable late tail.
   [Energy splits](references/ROOM_ACOUSTICS_CONTRACT.md#energy-splits)
5. **Compare by position and band.** Inspect curved
   or changing slopes. Keep the results for each
   position before pooling. Report unavailable
   values and the missing evidence.
   [Fixture values](references/VALIDATION_CASES.md)

Use `audio-impulse-response` to recover or qualify
the response. Use `audio-test-signals` to select a
measurement stimulus. [Optional offline reference](scripts/reference_room_acoustics.py)
