---
name: audio-sound-classification
description: Specify and evaluate audio classification tasks. Use for exclusive classes, multi-label clip tags, event annotation support, source-disjoint splits, decision thresholds, F1, and average precision.
---

# Sound classification

1. **Define the label and unit.**
   Pin the ontology and choose
   exclusive classification, clip
   tags, or timed events.
   [Prediction and annotation](references/SOUND_CLASSIFICATION_CONTRACT.md#prediction-and-annotation)
2. **Audit the data split.** Assign
   original recordings before you
   derive clips. Check every
   required independence key.
   [Source and group splits](references/SOUND_CLASSIFICATION_CONTRACT.md#source-and-group-splits)
3. **Check score support.** Match
   scores to clip and class IDs.
   Keep confirmed absence, unknown
   truth, and unreviewed labels
   visible in the record.
   [Eligible evidence](references/SOUND_CLASSIFICATION_CONTRACT.md#eligible-evidence)
4. **Score the operating point.**
   Freeze the thresholds on
   validation data. Report counts
   and F1 on the test support.
   [Operating point](references/SOUND_CLASSIFICATION_CONTRACT.md#operating-point)
5. **Check ranking and coverage.**
   Group tied scores when computing
   average precision. Report the
   classes that contribute to each
   summary.
   [Ranking and reports](references/SOUND_CLASSIFICATION_CONTRACT.md#ranking-and-reports)

Use [timebase sync](../audio-timebase-sync/SKILL.md)
to align timed annotations and predictions.
[Validation cases](references/VALIDATION_CASES.md) ·
[Offline reference](references/SOUND_CLASSIFICATION_CONTRACT.md#offline-reference)
