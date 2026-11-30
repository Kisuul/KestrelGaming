# Audio offline analysis validation cases

## FIR state and output extent

Use input `[0,0,1,0,0,0,0,2]` at origin 0 and FIR taps
`[1,1/2,1/4]`. Use zero extension at the declared edges.
The full convolution has ten output positions.

| Control | Expected result |
| --- | --- |
| One block, the partition `[0,3), [3,7), [7,8)`, or single-sample blocks | Full output `[0,0,1,1/2,1/4,0,0,2,1,1/2]` at ticks 0 through 9. |
| Same input with the causal prefix policy | Output ends at tick 8 exclusive. Conceptual tail positions 8 and 9 are outside the selected extent. |
| Two crop policies on `[3,5)` | The whole-record crop gives `[1/2,1/4]`. An isolated input with the causal prefix policy gives `[0,0]` on the same ticks. |
| Overlap-add of the three input blocks | Add the linear block outputs at ticks 0, 3, and 7. The summed values match the full output. |
| Circular convolution of the first three samples with length 3 | The linear block result is `[0,0,1,1/2,1/4]`. The circular result is `[1/2,1/4,1]` because the last two terms wrap. |
| Input `[1,unavailable,0,2]` with taps `[1,1/2,0]` | Full output `[1,unavailable,unavailable,2,1,0]`. The unavailable input affects ticks 1 and 2. The zero tap contributes no dependency. |

Repeat all 128 partitions of the eight-sample record. Compare
intervals, values, and extension flags. Repeat at origin
$2^{60}+73$ and compare local offsets with exact coordinates.

## Restart and duplicate handling

| Control | Expected result |
| --- | --- |
| Resume at tick 3 with history `[0,1]`, ordered oldest to newest | The suffix starting at tick 3 is `[1/2,1/4,0,0,2,1,1/2]`. |
| Resume at tick 8 before finishing | The input and output frontiers both equal 8. Finish emits `[1,1/2]` on `[8,10)`. |
| Resume the checkpoint after tail commit | The input frontier remains 8 and the output frontier is 10. Finish emits no new block. |
| Offer a duplicate, leave a hole between chunks, or change the decoder identity or filter plan on resume | Reject the inconsistent request. Keep the previous valid state. |

Compare restart with continuous execution at every input cut
from tick 0 through 8. On target storage, repeat a commit
attempt around a simulated interruption and inspect output
range ownership and persisted state.

## Frame, phase, and reduction controls

| Control | Expected result |
| --- | --- |
| Four-frame apertures with hop two on the eight-frame record. Split the input at 3 and 7. | Complete starts 0, 2, and 4. Centers 1.5, 3.5, and 5.5. The frame at 2 spans the cut at 3. |
| Unit impulse at tick 10 of 32 frames, with taps `[1,1/2]` and causal prefix | The causal result has nonzero values 1 and 1/2 at ticks 10 and 11. |
| Forward and reverse passes for that impulse, using zero initial state on each pass | The result has nonzero values 1/2, 5/4, and 1/2 at ticks 9 through 11. |
| One value 1 and a block of nine valid zeros | Sum of squares 1, valid count 10, and RMS $\sqrt{1/10}\approx0.316228$. The unweighted mean of the two block RMS values is 0.5. |
| Values `[1,unavailable,0]` | Sum of squares 1 and valid count 2. RMS $\sqrt{1/2}$. A block of unavailable values gives an unavailable RMS. |
| Pool a range twice or combine ranges from different decoded records | Reject the merge. Keep the original moments. |

[Regression checks](../../../tests/test_audio_offline_analysis.py) ·
[STFT frame geometry](../../audio-spectrogram-waterfall/references/STFT_WATERFALL_CONTRACT.md#frame-geometry)
