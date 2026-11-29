---
name: audio-loopback-latency
description: Measure software, electrical, or acoustic loopback latency between named taps. Use for realized probes, first and strongest returns, incomplete capture support, and apparent drift across repeated trials.
---

# Loopback latency

1. **Define the path.** Name the send event
   and return tap. Record the devices,
   buffering, processing, and measurement
   boundaries.
   [Path and timebase](references/LOOPBACK_LATENCY_CONTRACT.md#path-and-timebase)
2. **Capture the probe.** Use a distinct
   waveform. Record it on the send tap.
   Preserve the return and guard samples on
   the common clock.
   [Probe and support](references/LOOPBACK_LATENCY_CONTRACT.md#probe-and-support)
3. **Qualify the arrivals.** Use a declared
   delay range and match gates. Record the
   first qualified peak and all strongest
   peaks. Check whether a capture edge
   leaves part of the range unsupported.
   [Arrival selection](references/LOOPBACK_LATENCY_CONTRACT.md#arrival-selection)
4. **Compare trials.** Keep the route,
   clock, and arrival rule consistent.
   Report the distribution and unsuccessful
   trials for each operating condition.
   [Trial evidence](references/LOOPBACK_LATENCY_CONTRACT.md#trial-evidence)
5. **Check timing trends.** Fit paired
   counters within their epochs. Inspect
   residuals and use independent anchors
   to attribute the trend.
   [Counter trends](references/LOOPBACK_LATENCY_CONTRACT.md#counter-trends)

Use [cross-correlation](../audio-cross-correlation/SKILL.md)
for general lag checks and [impulse response](../audio-impulse-response/SKILL.md)
to recover the path response.
[Fixture values](references/VALIDATION_CASES.md) ·
[Optional offline reference](references/LOOPBACK_LATENCY_CONTRACT.md#offline-reference)
