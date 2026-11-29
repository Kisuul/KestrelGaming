# Voice activity fixture values

## Confirmation and readiness

Use 12 decision cells of 20 ms
at 16 kHz. Each cell spans 320
frames. Use the scores
`[1,5,6,3,1,1,1,9,8,1,1,1]`.
Confirm onset after two scores
at least 4. Confirm release
after two scores below 2. Use
zero-based cell indices. The
reference speech is $[1,5)$.

With complete 20 ms analysis
windows, confirm these boundaries.

| Boundary | Label | Evidence ready |
| --- | ---: | ---: |
| First onset | Cell 1, 20 ms | 60 ms |
| First release | Cell 4, 80 ms | 120 ms |
| Second onset | Cell 7, 140 ms | 180 ms |
| Second release | Cell 9, 180 ms | 220 ms |

The speech spans are $[1,4)$
and $[7,9)$ in cells. With
no collar, TP, FP, FN, and TN
are 60, 40, 20, and 120 ms.
Miss and false-alarm rates
are each $1/4$. Duration F1
is $2/3$.

## Timing and coverage probes

| Probe | Expected result |
| --- | --- |
| Split the callbacks after cells 1 and 9. | The spans and all readiness coordinates agree with one complete batch. |
| Use 30 ms windows on the same 20 ms grid. Provide the trailing guard. | Keep both spans and the duration totals. The first onset and release are ready at 70 ms and 130 ms. |
| In the 20 ms case mark the score for cell 0 ready at 100 ms. | The first onset stays at 20 ms and is ready at 100 ms. The release is ready at 120 ms. |
| Change cell 8 to score 1. | The isolated high score at cell 7 fails onset confirmation. Keep only $[1,4)$. |
| Mark cell 2 unavailable in the original case. | Pending onset clears. Keep only $[7,9)$. Common duration is 220 ms and excluded reference speech is 20 ms. |
| Mark cell 3 unavailable. End a separate trial after scores `[4,4,1]`. | Truncate the first original span at cell 3. Retain $[0,3)$ in the end case. Neither truncation has a confirmed release. |
| Use `[4,4,2,1,2,1,1]`. | Confirm onset at cell 0. A score of 2 clears a pending release. Confirm release at cell 5 with readiness at the end of cell 6. |

Repeat at a sample origin of
$2^{60}+51$. Keep the absolute
frame coordinates and the same
relative labels and readiness.

## Partial annotation scoring

In a separate 60 ms evaluation,
set predicted speech to
$[20,40)$ ms and reference
speech to $[10,35)$ ms. Supply
complete observed and annotated
coverage. TP, FP, FN, and TN
are 15, 5, 10, and 30 ms.
The miss rate is $2/5$ and
the false-alarm rate is $1/7$.

[Ven's research fixtures](../../../memory/projects/kisuul/kestrelgaming/handoffs/2026-11-26-audio-voice-activity-research-r01.md#executed-checks-and-portable-fixtures) ·
[Gauge's research audit](https://github.com/Kisuul/KestrelGaming/pull/57#pullrequestreview-6073437508)
