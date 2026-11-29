# Speech intelligibility validation cases

## Transcript scoring

Split the following English fixtures on whitespace.
Use unit edit costs and prefer diagonal, deletion,
then insertion at equal cost.

| Reference | Hypothesis | Substitutions, deletions, insertions | Reference words | WER |
| --- | --- | --- | ---: | ---: |
| `turn on the light` | `turn on a light now` | 1, 0, 1 | 4 | $1/2$ |
| `light` | `light then keep reading` | 0, 0, 3 | 1 | $3$ |
| Empty | `uh now` | 0, 0, 2 | 0 | Unavailable |
| `turn on the light` | `turn on` | 0, 2, 0 | 4 | $1/2$ |
| `red blue` | `blue red` | 2, 0, 0 | 2 | $1$ |
| Empty | Empty | 0, 0, 0 | 0 | Unavailable |

Pool the first three rows. Expect $S=1$, $D=0$,
$I=6$, and $N_{\rm ref}=5$. WER is $7/5$.
In the `red blue` row, a deletion and an insertion
also have cost two. Check the deterministic tie rule.

Use two IDs in one condition. For the first, use
reference `alpha` and an empty hypothesis.
For the second, use reference `beta` and
hypothesis `alpha beta`. Expect one deletion
and one insertion with pooled WER $2/2$.
Joining the words across IDs hides both errors.

For a missing recording, use reference
`turn on the light` and an unavailable hypothesis.
Retain four excluded reference words and the reason.
For an observed empty hypothesis with this same
reference, count four deletions.

## Paired envelope support

Use one sample per window and one sample per hop.
Use a shared exact clock epoch with origin zero.
Let the clean reference start at $b=2^{60}+62$
and the degraded track start at $b+3$. Use the
envelopes $[1,3,2,4]$ and $[2,6,4,8]$.

| Probe | Expected support and result |
| --- | --- |
| Supply the offset $+3$. | Four pairs at the exact requested starts. Correlation $+1$. |
| Supply the offset $+2$. | Three pairs. The four-position result is unavailable. |
| Supply the offset $+3$ and remove the second degraded frame. | Three pairs. The missing interior frame and its requested index remain visible. |
| Start the degraded track at $b-3$ and supply $-3$. | Four pairs. Correlation $+1$. |
| Use degraded values $[4,2,3,1]$ at the aligned positions. | Four pairs. Correlation $-1$. |
| Use a constant envelope on either side. | Four pairs. The correlation is unavailable because of zero variance. |

Repeat the delay checks with a larger hop and
window. Use a known offset on the grid. An
off-grid offset requires a new alignment or
resampling step before scoring.

## Single-band modulation

Use $\tau=0.10$ s, $f_m=4$ Hz, and a rate of
16,000 Hz for the sampled kernel. Sum its first
32,000 weights against $e^{-j2\pi f_m n/f_s}$
for a direct finite-response check.

| Probe | Expected magnitude |
| --- | ---: |
| Continuous kernel | $0.36969784757$ |
| Infinite discrete kernel | $0.36969788558$ |
| First 32,000 discrete weights | $0.36969788482$ |
| Continuous kernel with $P_s/P_n=4$ | $0.29575827806$ |

The omitted mass is about $2.06115\times10^{-9}$.
Check the finite and infinite magnitudes within that
truncation bound, allowing for numerical rounding.
Scale both powers by the same positive factor. The
relative modulation transfer stays the same.

At DC the continuous and infinite discrete magnitudes
are one. The first $N$ discrete terms have magnitude
$1-a^N$. At Nyquist the terms alternate in sign.
For $N=1$ the magnitude is $1-a$ at either frequency.
For $N=2$ the Nyquist magnitude is $(1-a)^2$.

These cases exercise transcript arithmetic, timing
support, and two analytic mechanisms. A listening
trial or an evaluation of a complete STI or STOI
method uses its own test data and protocol.
