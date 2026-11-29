# Perceptual quality validation cases

## Error and support

Use 100 samples starting at $b=2^{60}+63$.
Use ten disjoint windows of length ten. In normalized
amplitude units, error A is $0.01$ at every sample.
Error B is zero through the first 99 samples and
$0.1$ at the last sample. Use unit reference power.
For exact integer arithmetic, use error counts of
one and ten, with 100 counts per unit of amplitude.
Use reference power $10000$ in squared count units.

| Probe | Expected result |
| --- | --- |
| Score error A. | Whole mean square $10^{-4}$ in normalized units. All ten windows tie at $-40$ dB. |
| Score error B. | Whole mean square $10^{-4}$ in normalized units. Window $[b+90,b+100)$ is the sole maximum at $-30$ dB. |
| Shift the degraded start by $+3$ and then by $-3$ samples. Declare the corresponding signed offset. | The reference intervals, power, and coverage match the unshifted result. |
| Remove the last degraded sample in B. | The whole interval has $99/100$ paired samples. The last window has $9/10$. Withhold both affected powers. The other nine windows have measured zero power. |
| Move the error impulse to the one-sample tail of a 101-sample request. | Whole mean square $1/10100$. Every full ten-sample window has zero power. The tail is separately visible and has mean square $0.01$. |

## Channel and gain controls

Use a stereo signed error of $(0.1,-0.1)$ at every
sample. Both channel powers and their mean are $0.01$.
A mono mix with weights $(1/2,1/2)$ has zero power
and a level of $-\infty$. Weights $(3/4,1/4)$ give
mono power $1/400$. Repeat with the degraded planes
in reverse order and their original labels. The
label-based comparison gives the same powers.

Use reference $[-1,1]$ and degraded $[-1/2,1/2]$.
Expect residual mean square $1/4$. With a factor
of two applied to the degraded samples, the
residual power is zero. Preserve the gain change
if it belongs to the test objective.

## Rating weights

Use a scale from one to five. Give each supplied
rating a distinct trial ID. Keep the system, clip,
and listener on each trial.

| System | Easy clip | Hard clip | Pooled mean | Equal clip mean |
| --- | --- | --- | ---: | ---: |
| A | One rating of 5 | Nine ratings of 2 | 2.3 | 3.5 |
| B | Nine ratings of 4 | One rating of 1 | 3.7 | 2.5 |

The pooled summary ranks B higher. Equal clip
weights rank A higher. With easy and hard weights
$1:3$, the means are 2.75 for A and 1.75 for B.

Make the hard-clip ratings unavailable for A.
Its observed pooled mean is five. With equal clip
weights, its target weight coverage is $1/2$ and
its target mean is unavailable. Give the hard
clip zero weight and the easy clip positive
weight. Its target mean is five with full target
weight coverage.

These cases use constructed samples and ratings.
They check arithmetic, transformations, and
support rules. Collect listening or predictor
evidence for the intended condition.
