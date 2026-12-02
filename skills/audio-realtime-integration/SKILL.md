---
name: audio-realtime-integration
description: Integrate audio callbacks with bounded analysis workers. Use for callback deadline budgets, variable block sizes, single-producer single-consumer publication, stall and drop policies, sample coverage, and shutdown or restart verification.
---

# Audio real-time integration

Use [stream buffering](../audio-stream-buffering/SKILL.md) to trace
queue ownership and occupancy. Use [dropout detection](../audio-dropout-detection/SKILL.md)
when source coverage or playout fill is uncertain. Use
[visualization integrity](../audio-visualization-integrity/SKILL.md)
when a display must preserve missing analysis intervals.

1. **Establish the deadline.** Record the
   frame count, stream rate, host timing
   contract, and clocks. Check finish time
   against the deadline for each invocation.
   [Callback timing](references/REALTIME_INTEGRATION_CONTRACT.md#callback-timing)
2. **Bound callback work.** Preallocate the
   work space and hand off complete records.
   Define output and loss behavior when the
   worker stalls.
   [Record handoff](references/REALTIME_INTEGRATION_CONTRACT.md#record-handoff)
3. **Preserve source support.** Keep sample
   intervals and validity through analysis
   loss. Stop and drain the handoff before
   using its terminal coverage.
   [Source support and shutdown](references/REALTIME_INTEGRATION_CONTRACT.md#source-support-and-shutdown)
4. **Verify under load.** Replay the deadline
   and queue cases. Measure callback timing,
   audio xruns, and analysis delivery on the
   supported host.
   [Host verification](references/REALTIME_INTEGRATION_CONTRACT.md#host-verification)

[Validation cases](references/VALIDATION_CASES.md) ·
[Offline reference](references/REALTIME_INTEGRATION_CONTRACT.md#offline-reference)
