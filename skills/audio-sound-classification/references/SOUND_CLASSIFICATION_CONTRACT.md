# Sound classification contract

## Prediction and annotation

Declare the ontology release, class identifiers,
mapping, and prediction unit. Use the same labels
and support for annotation and prediction.

| Task | Decision |
| --- | --- |
| Exclusive classification | Select one class where the task supplies one eligible class per example. Declare the selection rule. |
| Multi-label clip tagging | Decide each class independently. A clip can contain several positive labels. |
| Timed event detection | Predict class and start and end times. Choose the event matching and time overlap rules for evaluation. |

A positive weak label means the class occurs
somewhere in the clip. Use strong annotations for
event intervals. Match clocks, time units, boundary
tolerances, and rules for simultaneous events.
Pin the event evaluation protocol and its version.
[AudioSet ontology](https://research.google/pubs/audio-set-an-ontology-and-human-labeled-dataset-for-audio-events/) ·
[AudioSet strong labels](https://research.google.com/audioset/download_strong.html) ·
[DCASE 2024 Task 4](https://dcase.community/challenge2024/task-sound-event-detection-with-heterogeneous-training-dataset-and-potentially-missing-labels) ·
[Event segmentation](../../audio-event-segmentation/SKILL.md)

## Source and group splits

Assign original recordings to partitions before
cropping, feature extraction, or augmentation.
Keep the source IDs through these steps. If a
clip combines recordings, carry all their original
IDs. Preserve native folds for a benchmark.
ESC-50 groups fragments from each original
recording in the same fold.

Declare the independence required for the
evaluation. Audit original source IDs and each
required key across the supplied partitions.
A speaker, session, device, or room can
be a key when its independence matters.
Audit each key independently. A distinct
combined tuple can contain a repeated key value.

Fit preprocessing with training data. Use
validation data to choose the model settings
and decision thresholds. Freeze those settings
for the held-out test. Record release and
partition definitions with the result.
[ESC-50 source folds](https://github.com/karolpiczak/ESC-50#esc-50-dataset-for-environmental-sound-classification) ·
[Analysis provenance](../../audio-analysis-provenance/SKILL.md)

## Eligible evidence

Align each score with its clip and class ID.
Pin the model, input tap, sample rate, channels,
window, feature scaling, and score scale.
Use a scale where larger scores give stronger
class evidence. Report any probability
calibration separately.

For each class and unit, use present,
confirmed absent, unknown, or unreviewed.
Use present and confirmed absent for scoring.
Keep unknown and unreviewed counts with each
class. Apply the dataset's annotation coverage
rules. Require a score for each eligible
cell in the bounded reference. Record a
missing required score as an input issue.
[Ties and annotation fixture](VALIDATION_CASES.md#ties-and-label-support)

## Operating point

For class $c$, count a positive decision
when $s_c\geq\theta_c$. Record $TP$, $FP$,
$FN$, and $TN$ on the eligible cells.
Positive support is $TP+FN$. Negative
support is $FP+TN$.

Compute precision from $TP/(TP+FP)$ and
recall from $TP/(TP+FN)$ when their
denominators are positive. Use

$$
F_1=\frac{2TP}{2TP+FP+FN}
$$

with a positive denominator. Otherwise
record $F_1$ as unavailable. An eligible
all-negative class can have $F_1=0$ if
it gives a false positive.

For micro $F_1$, pool the counts before
calculating the ratio. For macro $F_1$,
take the mean of the defined class values.
Report the contributing classes.
[F1 aggregation](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html) ·
[Six-clip fixture](VALIDATION_CASES.md#six-clip-fixture)

## Ranking and reports

For class average precision (AP), sweep distinct
score levels from high to low. Admit all eligible
items at a tied level together. At each level
$j$, compute precision $P_j$ and recall $R_j$
from the cumulative counts. With $R_0=0$, use

$$
\mathrm{AP}=\sum_j (R_j-R_{j-1})P_j.
$$

Set AP unavailable when eligible positive
support is zero. Report mean AP over classes
with defined AP and list those classes.
Use the benchmark's exact ranking and
averaging policy for comparisons.

Use AP for ranking and the fixed threshold
counts for the operating point. Report coverage
and results by class and evaluation condition.
Keep independent recording or group IDs for
uncertainty estimates when using repeated crops.
Use held-out recordings for claims about
model performance.
[Average precision](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html)

## Offline reference

[Reference](../scripts/reference_sound_classification.py) ·
[Regression checks](../../../tests/test_audio_sound_classification_reference.py)

Supply the split manifest with every original
source ID and any required group memberships.
The audit reports groups that cross partitions
and missing required memberships. It checks
only the supplied IDs and partitions.

Evaluate one audited partition with one
observation per clip and class. Supply up
to 4,096 clips and 64 classes. Include
explicit unknown or unreviewed states for
incomplete labels. Supply finite scores for
eligible cells. The reference verifies
the roster and score support before it
computes counts and ranking points. Use
the matching benchmark protocol to score
timed events.
