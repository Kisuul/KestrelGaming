# Surround analysis fixture values

Use the declared side-layout teaching
matrix for the stereo tests. The source
order is FL, FR, FC, LFE, SL, SR.

$$
A=\begin{bmatrix}
1&0&1/2&0&1/2&0\\
0&1&1/2&0&0&1/2
\end{bmatrix}.
$$

## Layout and basis responses

| Source description | Expected identity |
| --- | --- |
| WAVE mask `0x3F`, six channels | FL, FR, FC, LFE, BL, BR |
| WAVE mask `0x60F`, six channels | FL, FR, FC, LFE, SL, SR |
| WAVE mask zero with explicit unassigned policy | CH0 through CH5 |

The declared matrix takes the side layout
in its specified order. Verify rejection
of the back or unassigned layout. Restore
a permuted side layout by an explicit
permutation before the stereo comparison.

| Unit input | Left output | Right output |
| --- | ---: | ---: |
| FL | 1 | 0 |
| FR | 0 | 1 |
| FC | 1/2 | 1/2 |
| LFE | 0 | 0 |
| SL | 1/2 | 0 |
| SR | 0 | 1/2 |

The unit-input bound is 2 for each row.
The LFE column is explicitly discarded.
The FL-only probe touches a unit ceiling.

## Power and headroom

| Probe | Expected result |
| --- | --- |
| Drive all sources with $[+1,-1]$ in phase. | Both outputs are $[+2,-2]$. Sample peak is 2 and mean square is 4 per output. Both samples exceed a unit ceiling. |
| Use six orthogonal, zero-mean Walsh sequences of length eight. | The source second moments form the identity. Both output peaks are 2. Each output mean square is $3/2$. |
| Hold FC at one. Hold other sources at zero. | Both outputs are $1/2$ and give mean square $1/4$. |
| Drive FL and FR with $+1$ and $-1$. Average the stereo outputs. | The individual stereo levels remain one in magnitude. The mono value is a valid zero. |
| Apply a single $1/3$ coefficient to a unit source. | The declared power is $1/9$. The binary64 output uses a represented coefficient. Retain the numerical difference in power. |

For the Walsh fixture use frames $0$
through $7$. For source $j$ from $0$
through $5$, set the sign to $+1$ if
the parity of the set bits in
$n\mathbin{\&}(j+1)$ is even. Use $-1$
if it is odd. At frame zero all inputs
are positive.

## Bass feeds and observed output

Use the passband model
$\mathrm{Sub}=\mathrm{LFE}+(\mathrm{FL}+\mathrm{FR})/2$.
Identify the subwoofer output as its own
feed. The FL-only unit probe gives $1/2$.
The LFE-only unit probe gives 1. For an
alternate declared route with LFE gain
two, these outputs are $1/2$ and 2.

For a center-only unit input, predict
stereo $(1/2,1/2)$. Observe
$(5/8,3/8)$ at the same time and tap
with matching labels. The signed
observed-minus-predicted residual is
$(+1/8,-1/8)$.

For an identity route, start the left
prediction $[9,1/4,-1/2,1]$ at frame
$s=2^{60}+17$. Start the left observation
$[3/8,3/4,-1,8]$ at frame $s+1$ on the
same basis. Compare $[s+1,s+4)$.
The residual is $[1/8,5/4,-2]$ and
its signed peak is $-2$ at frame $s+3$.
The peak magnitude on the shared interval
is 1 for each capture. Keep the full
prediction peak of 9 in its own interval.

[Ven's research fixtures](../../../memory/projects/kisuul/kestrelgaming/handoffs/2026-11-26-audio-surround-analysis-research-r01.md#executed-checks-and-portable-fixtures) ·
[Gauge's research audit](https://github.com/Kisuul/KestrelGaming/pull/56#pullrequestreview-6072978716)
