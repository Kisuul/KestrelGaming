---
name: audio-offline-analysis
description: Preserve sample support through offline audio decoding, chunked filters, record crops, framed analysis, and restart. Use for FIR history and convolution tails, output ownership, checkpoint verification, and record-wide reductions such as pooled RMS.
---

# Audio offline analysis

1. **Declare the record.** Identify the
   source, decoder, trim, sample clock,
   channels, and requested interval.
   Choose the crop and edge policies.
   [Record and support](references/OFFLINE_ANALYSIS_CONTRACT.md#record-and-support)
2. **Carry the state.** Keep filter history
   and frame positions across chunks.
   Assign each output one owner. Apply
   the tail policy at the record end.
   [Filtering and framing](references/OFFLINE_ANALYSIS_CONTRACT.md#filtering-and-framing)
3. **Check restart and reduction.** Match
   the input and configuration. Commit the
   state with the output ranges. Combine
   valid counts and squared sums for RMS.
   [Restart and reduction](references/OFFLINE_ANALYSIS_CONTRACT.md#restart-and-reduction)
4. **Verify the support.** Compare a
   whole-record run with partitions, crops,
   and resumed runs. Check boundary values,
   missing support, and the final tail.
   [Validation cases](references/VALIDATION_CASES.md)

[Offline reference](references/OFFLINE_ANALYSIS_CONTRACT.md#offline-reference)
