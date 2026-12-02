# Voice activity contract

[Target and score](#target-and-score) · [Windows and cells](#windows-and-cells) ·
[Confirmation](#confirmation) · [Gaps and observation end](#gaps-and-observation-end) ·
[Evaluation](#evaluation) · [Offline reference](#offline-reference)

## Target and score

Define the target speech and the
measurement tap. Specify how to
annotate whispers, unvoiced consonants,
overlapping voices, singing, breaths,
and distant speech when relevant.
Keep the target consistent during
threshold selection and evaluation.

Declare the score and its units. For
energy contrast, record the band and
noise reference. Specify when the
noise estimate adapts, freezes, or
resets. Music and machinery can also
produce high energy. For a trained
scorer, record the model revision,
input requirements, preprocessing,
mode, and existing transition policy.
[WebRTC VAD interface](https://webrtc.googlesource.com/src/+/refs/heads/main/common_audio/vad/include/vad.h) ·
[WebRTC transition example](https://webrtc.googlesource.com/src/+/5bb3ccb3e2d3b4b8c50a3ad3c127b114a80a2eed/common_audio/vad/vad_core.c)

## Windows and cells

Record the clock, epoch, sample rate,
channels or mix, and any resampling.
Preserve the observed support of
each score and when it is ready.
Keep unavailable scores distinct
from scores on observed silence or
nonspeech.

Put each label on a disjoint,
half-open decision cell. In the
reference, a cell starts at frame
$s_j=s_0+jH$ and spans $[s_j,s_j+H)$.
The analysis window is
$[s_j,s_j+M)$, with hop $H$ and
window length $M\ge H$. Windows
can overlap. Use the cell spans
for duration and the window spans
for score support.
[Frame and clock handling](../../audio-onset-detection/references/ONSET_DETECTION_CONTRACT.md#frames-and-clock) ·
[Coverage in segmentation](../../audio-event-segmentation/references/EVENT_SEGMENTATION_CONTRACT.md#coverage-and-evaluation)

## Confirmation

While inactive, count consecutive
scores at or above the onset
threshold. Confirm onset when the
count reaches the declared minimum.
While active, count consecutive
scores below the release threshold.
Confirm release when its own count
reaches the declared minimum. Clear
a pending run when its condition
fails.

Assign each confirmed boundary to
the start of its first qualifying
cell. In order, retain the latest
ready time of accepted evidence.
Use that time when confirmation
occurs. An earlier delayed score
or gap notice can delay later
confirmation. Keep the boundary
and readiness timestamps. Measure
delivery at the actual consumer.

In the reference, the confirmed
release ends the label at the
first qualifying low cell. If a
design adds hangover, say whether
it extends the label or delays
delivery. Declare any revision
policy for provisional labels.
[Stream buffering](../../audio-stream-buffering/SKILL.md) ·
[Fixture values](VALIDATION_CASES.md)

## Gaps and observation end

Keep pending and active state across
ordinary callback splits. At an
unavailable interval, clear pending
confirmation. End an open speech
span at the preceding coverage
boundary. Mark this edge as a gap
truncation. Begin fresh state in the
next observed run. Begin a new
observation for a new clock epoch.

A score needs valid audio across
its declared analysis window. Mark
the affected cells unavailable
when a capture gap interrupts
that support. A scorer can also
withhold a score on complete audio.

When the observation ends, retain
observed cells. Truncate an open
span at the final cell end. Keep
its onset evidence. A truncation
carries no confirmed release.
[Discontinuities and epochs](../../audio-timebase-sync/references/TIMEBASE_CONTRACT.md#discontinuities-and-epochs)

## Evaluation

Establish the requested scoring
span. Intersect it with the observed
decisions and valid annotation
coverage. Use exact intervals to
score partial cells and gaps.
Report common duration, excluded
duration, and excluded reference
speech. Declare any boundary
collar in the annotation support.

| Quantity | Duration ratio |
| --- | --- |
| Speech miss rate | FN divided by TP plus FN |
| Nonspeech false-alarm rate | FP divided by FP plus TN |
| F1 | Twice TP divided by twice TP plus FP plus FN |

Use unavailable for a ratio with
a zero denominator. Keep onset and
release errors, evidence readiness,
and observed delivery delays in
the timing report. Check tails and
sustained false activations.

Set the thresholds on validation
recordings. Evaluate the scorer and
state rule on held-out speakers,
sessions, and noise. Use known
annotations for the stated target.
[Boundary matching and evaluation](../../audio-onset-detection/references/ONSET_DETECTION_CONTRACT.md#evaluate-the-detector)

## Offline reference

The [reference](../scripts/reference_voice_activity.py)
takes supplied scores on the pack's
one-component feature grid. Use
complete, clocked frame records.
Submit scores in cell order. Mark
unavailable cells with their gap
length and readiness. Pass
ordinary callback batches through
the same detector. Call the end
operation at the end of the
observation. The limit is 4,096
cells including declared gaps.

The detector emits confirmed
boundaries and returns the final
speech and observed intervals.
The duration scorer accepts
prediction and reference on the
same sample epoch and tap. Provide
ordered, disjoint intervals with
speech within the respective
observed or annotated support.
The scorer accepts up to 4,096
intervals per list.
