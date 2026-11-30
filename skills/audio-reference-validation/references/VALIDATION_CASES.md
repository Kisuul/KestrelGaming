# Audio reference validation cases

These cases use rectangular, real inputs at 16 kHz, an
unscaled forward transform, and no detrend. Check folded bin
power in squared signal units with a fixture absolute
allowance of $10^{-14}$ and relative allowance zero. Use an
absolute allowance of $10^{-10}$ Hz for the frequency grid.
Keep exact integers and states exact.

## Independent scale anchor

Use $x=[3.5,0.5,-0.5,0.5,3.5,0.5,-0.5,0.5]$. The eight
squares sum to 26. Independently, the input is a DC value
of 1 plus an interior cosine at bin 2 with peak 2 and an
alternating component with peak 0.5. Their mean-square
contributions are 1, 2, and $1/4$. For an eight-point
transform, the nonnegative DFT coefficients are
$[8,0,8,0,4]$ and the folded bin powers are $[1,0,2,0,1/4]$.

Compare the prior FFT and PSD reference results to the
independent anchors. Convert density to bin power with the
actual bin spacing. For the top odd-frequency bin, use
$x[n]=\cos(2\pi\cdot 4n/9)$ for nine samples. A unit-peak
coherent cosine has mean square $1/2$ over those samples.

| Check | Expected result | Deliberate wrong result |
| --- | --- | --- |
| Even endpoint weights | Total power $13/4$. DC is 1 and Nyquist is $1/4$. | Double both unpaired bins. Total becomes $9/2$. First divergence is bin 0. |
| Odd length 9 | Power $1/2$ at bin 4 and zero elsewhere. | Give the last bin the even Nyquist weight. Bin 4 gives $1/4$. |
| Pad eight samples to length 32 | Total $13/4$. Powers at shared frequencies in bins 0, 8, 16 are $1/4,1/2,1/16$. | Use the padded length in place of the observed length in the power normalization. Total becomes $13/16$. |
| DC preserved | DC bin power 1 and total $13/4$. | Remove the mean while reporting a raw-power profile. DC becomes zero and total becomes $9/4$. |
| Gain of −2 | Each bin power multiplies by four. Total becomes 13. | The endpoint bug also multiplies every bin by four, from total $9/2$ to 18. The absolute anchor detects it. |
| Bin identity | Bin 0 has power 1 and bin 2 has power 2. | Swap bins 0 and 2. The integral stays $13/4$. The ordered comparison fails at bin 0. |

## Support and acceptance boundaries

Request eight samples starting at $2^{60}+68$. With the
sample at start plus 2 absent, record seven observed ticks
and an unavailable whole-record power with reason
`incomplete sample support`. If the value at that tick is
an observed zero, keep all eight ticks and expect mean
square $103/32$. Compare the exact ticks before the power.

| Boundary | Expected comparison |
| --- | --- |
| Absolute floor near zero | With $a=b=0.001$ and $r=0$, errors 0.000999 and 0.001 pass. Error 0.001001 fails. |
| Reference-relative term | With the same allowances and $r=100$, the exact bound is 0.101. Observations 100.101 and 99.899 pass. Observation 100.10105 fails. Use exact decimal values for the boundary. |
| Shape and kind | Reversing channel IDs or dropping a component fails. Zero, explicit unavailability, and a missing observation have different outcomes. |
| Nonfinite | A finite expected result fails on any infinity or NaN. A declared exact signed infinity needs the same sign. An exact float zero check preserves its sign. |

[Executable cases](../../../tests/test_audio_reference_validation.py)
