# Audio real-time integration validation cases

## Deadline arithmetic

Use rate 48 kHz. Times below are relative to release and
in milliseconds. For a nominal deadline, use $N/f_s$ after
release. Finish at the deadline gives zero margin and meets
this model.

| Control | Expected result |
| --- | --- |
| Nominal duration at 64, 128, and 256 frames | $4/3$, $8/3$, and $16/3$ ms |
| Three 64-frame callbacks start at release with costs 0.9, 0.9, and 1.8 ms | Mean cost $6/5$ ms. The last margin is $-7/15$ ms, the only miss. |
| A 64-frame callback starts 0.5 ms late and costs 0.9 ms | Finish at $7/5$ ms. Margin $-1/15$ ms. |
| A 64-frame callback finishes exactly at $4/3$ ms | Margin zero. Meets the deadline. |
| A 128-frame callback starts at release and costs 1.8 ms | Margin $13/15$ ms under the nominal deadline. Margin $-3/10$ ms with a supplied 1.5 ms deadline. |
| Supply a start and finish with no deadline | Keep execution cost. Margin and miss state are unavailable. |

Repeat the late-start case at a large absolute timing origin
with exact coordinates. The local duration, delay, and
margin stay the same. When comparing availability age across
clocks, map the source anchor first. For a 96-frame block
starting at 0 ms and a result available at 12 ms on the
same clock, the age relative to the exclusive end is 10 ms.

## Analysis handoff

Use one optional analysis record per callback. Set capacity
to two occupied slots and the block limit to 96 frames.
Start the source epoch at tick 0. Consume by claiming and
releasing a record. A drain completes all pending reads.
The fixture models a contiguous callback tap.

| Schedule | Expected delivery and coverage |
| --- | --- |
| Offer 96, 48, 96. Consume one. Offer 48 and drain. Offer 48 and drain again. Stop. | Delivery `[0,96), [96,144), [240,288), [288,336)`. One drop `[144,240)`. Coverage $240/336=5/7$. |
| Offer 96, 48. Claim and hold the oldest. Offer 48. Release the claim, offer 48, and drain. Stop. | The held slot stays occupied. Delivery `[0,96), [96,144), [192,240)`. One drop `[144,192)`. Coverage $192/240=4/5$. |
| Offer 96, 48, 96. Stop when full. Drain. | Terminal end 240 and one dropped record of 96 frames. Delivery `[0,96), [96,144)`. Tail loss `[144,240)`. Coverage $144/240=3/5$. |
| Offer 96, 48, 48, 16. Stop and drain. | The two omissions form one gap `[144,208)`. Dropped record count 2, dropped frame count 64. Coverage $144/208=9/13$. |
| Stop and drain without offers. | Final end equals origin. Delivered count and drop counts are zero. Coverage is unavailable. |
| Close the old epoch, then open a fresh epoch at tick 0 and deliver its first 48-frame record. | The new epoch reports $48/48$. The old epoch retains its own gap report. |

Repeat with origin $2^{60}+72$. Local offsets and coverage
fractions stay the same. Check that a pending or held slot
prevents final coverage. Check that a stale release, wrong
epoch, noncontiguous interval, or oversized record leaves
the accepted queue and source cursor intact. A valid offer
that encounters a full queue advances the source cursor and
contributes to the loss counters.

For the live-host matrix, measure output when the optional
analysis worker stalls. Check host xrun telemetry even when
all analysis records arrive. Check delivered validity and
window support after a lost record. Use the event replay for
the reported intervals and the live test for timing and
concurrent behavior.

[Regression checks](../../../tests/test_audio_realtime_integration.py) ·
[Host verification](REALTIME_INTEGRATION_CONTRACT.md#host-verification)
