# Audio color scale design contract

[Measurement evidence](#measurement-evidence) ·
[Range and state](#range-and-state) ·
[Palette mapping](#palette-mapping) ·
[Rendered contrast](#rendered-contrast) ·
[Offline reference](#offline-reference)

## Measurement evidence

Record the input statistic, unit, reference, source and support.
For example, label a spectrogram cell as covered mean PSD over
its time aperture and frequency band. Keep its coverage and the
original value with the cell. Aggregate power or density in
linear units before converting it to a level. If a source already
provides the declared level, use it directly. A display floor
changes the palette coordinate and leaves the analysis value
available for the cursor and export.
[Visualization integrity](../../audio-visualization-integrity/references/VISUALIZATION_INTEGRITY_CONTRACT.md#spectral-projection)

## Range and state

For absolute comparison, use the same statistic, unit, reference,
bounds, normalization, and palette across the views. Match palette
quantization and output color space when comparing rendered colors.
Use adaptive bounds to show variation within a view. Label its
range mode and limits and save them with the result. When inputs
give no finite increasing range, show that the range is unavailable
or apply a declared fallback and label its limits.

Use the same mapping for data and legend ticks. Label the quantity,
unit, reference, bounds, and any center or phase seam. Record the
palette and its sampling or quantization rule with the mapping.
Use the original values for cursor readings and exports, including
when multiple values fall in one color bin.

| Input state | Coordinate and retained information |
| --- | --- |
| Valid value within bounds | Mapped coordinate and original value, including exact boundary values |
| Finite value outside bounds | Nearest endpoint with a below-range or above-range state and the original value |
| Confirmed zero power on a logarithmic level scale | Floor coordinate and a zero-power state for the $-\infty$ level |
| Unavailable measurement | Unavailable state with its reason and support |
| Unexpected nonfinite input | Invalid input with its reason |

A finite level of 0 dB means the measured value equals the
declared reference. Determine a logarithmic zero-power state
from the linear statistic and its validity. For a linear scale,
map an observed zero as an ordinary value. Give clear text,
shape, pattern, or another cue when a state or distinction
must be identifiable without color. Keep the cue on the legend,
plot, or associated readout where the user needs it.
[WCAG 2.2 use of color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html)

## Palette mapping

### Sequential

For an ordered statistic such as band power, use a ramp with an
ordered lightness progression. For increasing finite endpoints
$a,b$ and input $x$, use

$$
t=\operatorname{clip}\!\left(\frac{x-a}{b-a},\,0,\,1\right).
$$

Test the quantized colors in output order. Check for plateaus
and reversals. Use a stated perceptual lightness measure to
assess the ramp. The relative-luminance diagnostic below can
detect luminance reversals. Assess perceptual spacing and
distinguishable steps in the target presentation.

### Diverging

For differences about a meaningful reference, use a palette
with a neutral center. For $a<c<b$, map both sides of the
reference $c$ and clip the result.

$$
t=\operatorname{clip}\!\left(
\begin{cases}
\dfrac{x-a}{2(c-a)}, & x\le c,\\[4pt]
\dfrac{1+(x-c)/(b-c)}{2}, & x>c
\end{cases}
,\,0,\,1\right).
$$

Set equal endpoint distances from $c$ when equal signed
magnitudes need equal distances from neutral. If the spans
differ, label both endpoints and the center. Show the center
tick at $t=1/2$ and place the other legend ticks with the same
piecewise mapping used for data.

### Cyclic

For phase or another wrapped angle, record the origin $x_0$,
positive period $P$, unit, and direction $d$ with $d=1$ for
forward and $d=-1$ for reverse. Choose the phase reference,
such as the ordered channel pair. Preserve unavailable phase
where the analysis cannot establish an angle. Map available
angles with a nonnegative remainder.

$$
t=\frac{(d(x-x_0))\bmod P}{P},\qquad 0\le t<1 .
$$

Use a palette whose colors join continuously across the seam.
Check the endpoint convention and the quantized neighbors on
both sides of the seam. The angle equivalence follows from
the wrap. The seam's appearance depends on the palette and
its rendering.

### Qualitative

For named channels, classes, or states, map each stable
identifier to its color and its label or shape. Keep these
assignments when items disappear, reappear, or change order.
Check the intended distinctions under the relevant color
vision deficiencies and presentation modes.
[Crameri et al.](https://doi.org/10.1038/s41467-020-19160-7) ·
[Matplotlib colormap guidance](https://matplotlib.org/stable/users/explain/colors/colormaps.html)

## Rendered contrast

Identify which text, controls, or parts of the graphic carry
information. Check each relevant foreground and adjacent
background pair in the supported themes and interactive states.
Use the effective opaque presentation colors after composition
and output mapping. For example, a legend over a varying
spectrogram can encounter several adjacent backgrounds. Check
the applicable pairs or provide a backing with known contrast.
Record theme, renderer, element role, opacity, and color pair.

For normalized encoded sRGB component $c$, compute its linear
component $f(c)$.

$$
f(c)=
\begin{cases}
c/12.92, & c\le0.04045,\\
((c+0.055)/1.055)^{2.4}, & c>0.04045.
\end{cases}
$$

For encoded components $R,G,B$, obtain relative luminance
$Y=0.2126f(R)+0.7152f(G)+0.0722f(B)$. For the two luminances,
compute $(Y_{\rm light}+0.05)/(Y_{\rm dark}+0.05)$.
Compare the computed ratio before rounding it for display.
[WCAG 2.2 relative luminance](https://www.w3.org/TR/WCAG22/#dfn-relative-luminance)

| WCAG 2.2 criterion | Applicable foreground information | Minimum ratio |
| --- | --- | ---: |
| 1.4.3 Contrast (Minimum) | Normal text | 4.5:1 |
| 1.4.3 Contrast (Minimum) | Large-scale text | 3:1 |
| 1.4.11 Non-text Contrast | Applicable UI component information and parts of graphics required for understanding | 3:1 |

Apply the criterion's role, adjacency, size rules, and
exceptions. Verify the text and essential marks with the
intended renderer and inspect the color-independent cues.
[Text contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) ·
[Non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html)

## Offline reference

[Reference](../scripts/reference_color_scale_design.py) ·
[Validation cases](VALIDATION_CASES.md) ·
[Regression checks](../../../tests/test_audio_color_scale_design.py)

Supply a finite scalar and declared bounds or a phase origin
and period. The reference computes exact coordinates for
the supplied numeric values. Supply an unavailable state
without a numeric value. Use the explicit logarithmic floor
state for confirmed zero power. The caller retains the
measurement record, including support and coverage, and
supplies any adaptive bounds or fallback.

Supply effective opaque encoded sRGB triples and the applicable
minimum for the contrast calculation. It uses 48 significant
decimal digits for the transfer and ratio and compares the
computed ratio before display rounding. Resolve threshold
decisions within the numeric uncertainty with higher precision.
The sequential diagnostic reports adjacent luminance reversals
for the given colors. Assess plateaus, perceptual spacing,
palette continuity, composition, and legibility in the actual
presentation.
