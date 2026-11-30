# Sound classification validation cases

## Six-clip fixture

Score both classes at threshold $0.5$.
A label of one means present and zero means
confirmed absent. Use scores at or above the
threshold as positive decisions.

| Clip | A label | B label | A score | B score |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1 | 0 | 0.9 | 0.1 |
| 2 | 0 | 1 | 0.8 | 0.9 |
| 3 | 1 | 1 | 0.7 | 0.4 |
| 4 | 0 | 0 | 0.6 | 0.2 |
| 5 | 0 | 0 | 0.2 | 0.3 |
| 6 | 0 | 1 | 0.1 | 0.5 |

| Class | TP | FP | FN | TN | F1 | AP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 2 | 2 | 0 | 2 | $2/3$ | $5/6$ |
| B | 2 | 0 | 1 | 3 | $4/5$ | $1$ |

Micro F1 is $8/11$. Macro F1 is $11/15$.
Mean AP is $11/12$. B ranks all positives
ahead of its negatives. The threshold
keeps the positive at $0.5$ and misses the
positive at $0.4$. Use a separate validation
decision to select a deployment threshold.

## Ties and label support

| Probe | Expected result |
| --- | --- |
| Use scores $[0.9,0.8,0.8,0.7,0.2]$ with labels $[1,0,1,0,1]$. | AP is $34/45$. Both items at $0.8$ enter the same step. Reordering inputs preserves AP. |
| Give a positive and a negative score $0.8$ and a second negative score $0.2$. | AP is $1/2$. |
| Add a clip with unknown A at $0.99$ and confirmed absent B at $0.75$ to the six-clip fixture. | A has its original counts and AP. B has $(TP,FP,FN,TN)=(2,1,1,3)$ and AP $29/36$. |
| In a separate class, use two confirmed negatives at scores $0.8$ and $0.1$. | AP is unavailable. One false positive at threshold $0.5$ gives F1 zero. |
| Use two confirmed negatives below threshold. | AP and F1 are unavailable. The two true negatives remain in the counts. |
| Use only unknown and unreviewed labels. | Both masks remain visible. There are no eligible cells. |
| Supply a present label with no score. | Report a required score missing. |

## Split provenance

Use distinct clip IDs for all examples.
Put sources `take-2` and `take-7` in training
and `take-7` and `take-13` in test.
Expect one source conflict for `take-7`.
Retain both partitions and their affected
clip IDs. Repeat with a test clip that
combines `take-7` and another original.
The same source conflict is visible.

Use different recordings of `speaker-1`
in training and test. Require speaker
independence. Expect a conflict on the
speaker key even though the original
recording IDs differ.

Remove a required speaker membership.
Mark the split audit unqualified and
preserve the missing key and clip ID.
Use the complete roster from a qualified
partition for metric checks.

These cases use supplied labels and scores.
Use a fit and a held-out evaluation to
measure acoustic classification performance.
