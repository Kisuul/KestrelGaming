# Source separation validation cases

Use $s=[1,-1,1,-1]$, $v=[1,1,-1,-1]$,
and $t=[1,-1,-1,1]$. The three vectors
have energy 4 and are mutually orthogonal.
Use the supplied alignment and preserve
the raw samples. Compare the dB values
within $10^{-8}$ dB.

## Gain and baseline

Use target $s$ and mixture $m=s+v$.

| Estimate | Signed gain | $P$ | $R$ | SI-SDR (dB) | Raw MSE |
| --- | ---: | ---: | ---: | ---: | ---: |
| $m$ | 1 | 4 | 4 | 0 | 1 |
| $\tfrac12s+\tfrac18v$ | $\tfrac12$ | 1 | $\tfrac1{16}$ | 12.041199827 | $\tfrac{17}{64}$ |
| $s+\tfrac14v$ | 1 | 4 | $\tfrac14$ | 12.041199827 | $\tfrac1{16}$ |

Each separator estimate improves on the
mixture by $12.041199827$ dB. The two
gains and the two raw error values differ.

| Control | Expected result |
| --- | --- |
| Estimate $-s$, reference $s$ | Gain $-1$, SI-SDR $+\infty$, raw MSE 4. |
| Estimate $v$, reference $s$ | Gain 0, SI-SDR $-\infty$, raw MSE 2. |
| Observed zero estimate, reference $s$ | Gain 0, $P=R=0$, SI-SDR unavailable. |
| Estimate $v$, observed zero reference | Projection unavailable, leakage mean square 1. |
| Estimate $v$, all-ones reference, remove means | DC-only reference, projection unavailable, raw MSE 2. |
| Estimate $s+1$, reference $s$ | SI-SDR 0 dB with DC retained and $+\infty$ after mean removal. Raw MSE 1 in both profiles. |
| Stereo estimate $(s+1,-s-2)$, reference $(s,s)$, remove means | Joint gain 0, $P=0$, $R=8$, SI-SDR $-\infty$, raw MSE $\tfrac92$. |

When the baseline has an infinite score,
keep the improvement unavailable even if
the separated score is finite.

## Source mapping and mixture closure

Let $\Vert$ denote concatenation. Take
references $A=s\mathbin{\Vert}s$ and
$B=v\mathbin{\Vert}v$ and use their sum
as the mixture. Return anonymous outputs
$u=s\mathbin{\Vert}v$ and
$w=v\mathbin{\Vert}s$.

- The reference-sum and estimate-sum
  residuals are zero. Each whole-record
  pair has gain $\tfrac12$, $P=2$,
  $R=6$, and SI-SDR $-4.771212547$ dB.
- Both possible assignments give
  $\sum q=\tfrac12$. Report the tie and
  select $(A,u),(B,w)$. With this fixed
  mapping the first half scores $+\infty$
  for each target. The second half scores
  $-\infty$ for each target. Independent
  rematching would give perfect scores
  in both halves.

| Mapping control | Expected result |
| --- | --- |
| $A=s,B=v$ with $u=v,w=s$ and extra $s+v$ | Select $(A,w),(B,u)$ uniquely with $\sum q=2$. Report the extra stream. |
| $A=s,B=v$ with $u=3s+2v,w=s+t$ | Select $(A,w),(B,u)$ with $\sum q=\tfrac12+\tfrac4{13}$. The largest individual weight is $q(A,u)=\tfrac9{13}$. |
| $A=s,B=v,C=t$ with $u=v,w=t$ | Select $(B,u),(C,w)$ and report $A$ as unpaired. Keep the baseline for $A$. |
| Whole target $s\mathbin{\Vert}0$ paired with $s\mathbin{\Vert}v$ | On the inactive second half, preserve the mapping and report leakage mean square 1. |

For additive mixture $s+v$, estimates
$s,v$ give reconstruction MSE 0.
Add a returned $s-v$ and the MSE is 2.
Return $s$ alone and the MSE is 1.
Return no estimates and the MSE is 2.
If a submitted estimate has a support
gap, the whole estimate-sum error is
unavailable. If the supplied mixture is
$s+v+1$ and the references remain $s,v$,
the reference-sum MSE is 1. A reference
tolerance of 0 withholds source scores.
A tolerance of 1 qualifies the reference
sum, with or without mean removal in
the source metric.

## Signed alignment

Use an impulse $[0,1,0,0]$ with reference
start $b=2^{60}+66$. Store an estimate with
the same values at start $b+\ell$.
Check $\ell=-3$ and $\ell=+3$.

- Map $n_c=n_m+\ell$. Both offsets give
  4 of 4 paired positions and $+\infty$ dB.
- Map $n_c=n_m+\ell-1$. The observed interval
  is $[b+1,b+4)$ and the whole-unit estimate
  score is unavailable. The mixture baseline
  retains its requested support.
- Keep the correct map and move the impulse
  one sample later. Complete support remains
  and SI-SDR is $-\infty$ dB.

[Reference checks](../../../tests/test_audio_source_separation_reference.py)
