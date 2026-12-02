# Audio visualization integrity validation cases

## Waveform support and extrema

Use sixteen sample positions. At ticks 2 and 9 use values
1 and $-1/2$. The spans `[4,8)` and `[13,15)` are
unavailable. Every other position is a measured zero.
Add $B=2^{60}+70$ to all tick coordinates for a large-origin
check. Use exact ticks when comparing geometry.

| Four-column bucket | Count | Minimum, maximum | Observed pieces | Retained line ticks per piece |
| --- | ---: | --- | --- | --- |
| `[0,4)` | 4 | 0, 1 | `[0,4)` | 0, 2, 3 |
| `[4,8)` | 0 | Unavailable | None | None |
| `[8,12)` | 4 | −0.5, 0 | `[8,12)` | 8, 9, 11 |
| `[12,16)` | 2 | 0, 0 | `[12,13)` and `[15,16)` | 12 and 15 in separate pieces |

Draw three paths with ticks `(0,2,3)`, `(8,9,11,12)`, and
`(15)`. The middle path continues across the bucket boundary
at tick 12. The final path starts after a gap within that
bucket. Reading only the first tick of each bucket gives
`[0, unavailable, 0, 0]` and loses both extrema and the
interior gap.

| Viewport and cursor control | Expected result |
| --- | --- |
| Width 3 | Edges 0, 5, 10, 16 and counts 4, 2, 4. Tick 10 lies in column 2. Direct floor of $10\cdot 3/16$ incorrectly assigns column 1. |
| Width 5 | Edges 0, 3, 6, 9, 12, 16 and counts 3, 1, 1, 3, 2. |
| Width 1 | The bucket retains all three observed runs and both extrema. An exact cursor at tick 1 gets its original zero even if the reduced path omits that tick. |
| Width 17 | Original points remain in runs `[0,4)`, `[8,13)`, and `[15,16)`. |
| Exact cursor at tick 13 | The final bucket has two observed samples. The original sample at tick 13 is unavailable. |

## Spectral support and scale

Use adjacent cells `[0,1)` and `[1,4)` Hz with densities
1 and 0.01 V²/Hz. Use exact decimal values in the power and
coverage checks. Compare finite level values within
$10^{-8}$ dB.

| Band or control | Expected result |
| --- | --- |
| Full band `[0,4)` Hz | Power 1.03 V² and mean density 0.2575 V²/Hz. The mean is −5.892227666 dB relative to 1 V²/Hz. A width-weighted mean of the dB ordinates gives −15 dB. |
| Clip to `[0.5,2)` Hz | Cell overlaps 0.5 and 1 Hz. Power 0.51 V² and mean density 0.34 V²/Hz. |
| Split at 2 Hz | Subband powers 1.01 and 0.02 V² sum to 1.03 V². |
| Mark `[1,3)` Hz unavailable | Coverage 2 of 4 Hz. Covered power 1.01 V² and covered mean 0.505 V²/Hz. |
| Request only the gap | Covered width zero. Power and density unavailable. A valid all-zero-density band instead gives zero power with complete coverage and $-\infty$ dB. |
| Unequal endpoint cells | Place powers $[1,0,2,0,1/4]$ in cells with edges $[0,1000,3000,5000,7000,8000]$ Hz. Divide each power by its own width to get density. Recombined power is 3.25 V². DC and Nyquist retain 1 and 0.25 V². |

For a four-sample STFT window and two-sample hop, use apertures
`[0,4)`, `[2,6)`, and `[4,8)`. Centers are 1.5, 3.5, and
5.5. The first complete-frame boundaries are 4, 6, and 8.
Use disjoint display slots `[0,2)`, `[2,4)`, and `[4,6)`.
Withhold the middle result and keep its slot unavailable.
The three scheduled apertures have 12 frame-sample memberships
over eight distinct sample positions.

[Regression checks](../../../tests/test_audio_visualization_integrity.py)
