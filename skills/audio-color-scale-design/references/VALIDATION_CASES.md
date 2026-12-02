# Color scale design validation cases

Use the declared quantities, units, and references.
Compare the state and original value as well as the
palette coordinate.

## Scale and data states

Use traces A `[-80,-60,-40]` and B `[-40,-20,0]` with the
same level statistic and full-scale reference in dBFS.

| Control | Expected result |
| --- | --- |
| Adaptive ranges A `[-80,-40]` and B `[-40,0]` | Both give `[0,1/2,1]`. The adaptive colors hide the 40 dB offset. |
| Shared range `[-80,0]` | A gives `[0,1/4,1/2]` and B gives `[1/2,3/4,1]`. Both values of −40 dBFS map to 1/2. |
| Inputs `[-85,-80,0,1,missing]` on the shared range | Positions `[0,0,1,1,unavailable]`. States are below range, in range, in range, above range, and unavailable. |
| Confirmed zero linear power, used with the same logarithmic scale | Floor coordinate 0 with a zero-power state. Finite 0 dBFS has coordinate 1 and is in range. |
| Missing band power from zero covered width | Unavailable with no coordinate. A valid zero-density cell has covered width and maps as zero power on the log scale. |
| Constant or reversed bounds | Reject the range. At the interface, show that the range is unavailable or apply and disclose the declared fallback. |
| NaN or an unqualified infinity | Reject the numeric input. |

## Signed and cyclic quantities

| Control | Expected result |
| --- | --- |
| Signed values `[-6,0,6]` dB with the same endpoints and center 0 | Positions `[0,1/2,1]`. |
| Signed values `[-6,-3,0,9,18]` dB on `[-6,18]` with center 0 | Positions `[0,1/4,1/2,3/4,1]`. A single linear endpoint map puts 0 at 1/4. |
| Phase `[-540,-180,180,540]` degrees with origin −180° and period 360° | All four map to 0 on both orientations. |
| Phase `[-179,179]` degrees on that scale | Forward positions `[1/360,359/360]`. Reverse positions `[359/360,1/360]`. |
| Phase with zero period | Reject the scale. |

In the rendered cyclic palette, inspect the seam and the
nearby quantized colors from both directions. Keep the phase
reference and unit visible. For a sequential strip that
should increase in lightness, use the encoded sRGB samples
`#000000, #404040, #808080, #7F7F7F, #FFFFFF`. The
luminance reverses from `#808080` to `#7F7F7F`.
For categories, change the order of displayed classes and
hide then restore one. Check that each stable identifier
keeps its color and its label or shape.

## Encoded sRGB contrast

Use opaque encoded sRGB pairs. The displayed ratios below
are rounded for reporting. Evaluate pass or fail from the
computed ratio before rounding.

| Foreground | Background | Ratio | Minimum | Result |
| --- | --- | ---: | ---: | --- |
| `#777777` | White | 4.478089454 | 4.5 | Fail |
| `#767676` | White | 4.542224960 | 4.5 | Pass |
| `#959595` | White | 2.995346136 | 3 | Fail |
| `#949494` | White | 3.033469826 | 3 | Pass |
| `#747474` | Black | 4.492948073 | 4.5 | Fail |
| `#757575` | Black | 4.557768320 | 4.5 | Pass |
| `#595959` | Black | 2.997974565 | 3 | Fail |
| `#5A5A5A` | Black | 3.044834662 | 3 | Pass |
| `#C8C8C8` | White | 1.673092296 | 4.5 | Fail |

The two failing cases near 3:1 both display as 3.00:1
at two decimal places. Black against white gives 21:1.
Identical colors give 1:1. Full red, green, and blue give
relative luminances 0.2126, 0.7152, and 0.0722.

For a stipulated blend in encoded sRGB, composite
`#767676` at 40% opacity over white and round to the nearest
8-bit code. Each component is $0.4(118)+0.6(255)=200.2$
before quantization, so supply `#C8C8C8` against white.
In an actual renderer, determine the effective pair from its
composition, output, and quantization rules. Check meaningful
adjacent colors in the intended themes and interactive states.

[Regression checks](../../../tests/test_audio_color_scale_design.py) ·
[Contrast method](COLOR_SCALE_DESIGN_CONTRACT.md#rendered-contrast)
