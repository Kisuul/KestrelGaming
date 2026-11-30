# Audio visualization integrity contract

[Display evidence](#display-evidence) ·
[Waveform projection](#waveform-projection) ·
[Spectral projection](#spectral-projection) ·
[Verification](#verification) ·
[Offline reference](#offline-reference)

## Display evidence

Record the source tap, sample clock, epoch, sample rate, ordered
channels, and input support. Keep the statistic, unit, reference,
and validity with each output. Record axis direction, viewport,
display grid, aggregation, and interpolation. Preserve the
analysis value and its provenance through display clipping,
rounding, and color mapping. Start a new epoch when the
acquisition or analysis changes the meaning of the displayed
values.
[Timebase](../../audio-timebase-sync/references/TIMEBASE_CONTRACT.md) ·
[Analysis provenance](../../audio-analysis-provenance/references/PROVENANCE_CONTRACT.md)

Give a known marker its original coordinate. If only an
aggregate is available, return the statistic, interval, and
observed support. For exported samples, include clock, epoch,
channel, tick, and units. For exported aggregates, include their
support, coverage, and statistic. Encode exact coordinates in a
representation that preserves them. Keep observed zeros,
unavailable spans, and synthetic replacements identifiable.
[Dropout and coverage](../../audio-dropout-detection/references/DROPOUT_DETECTION_CONTRACT.md#source-coverage)

## Waveform projection

For a viewport that starts at sample $s$, covers $L$ frames, and
has $1\le W\le L$ columns, assign column $j$ this support.

$$
[s+\lfloor jL/W\rfloor,\ s+\lfloor(j+1)L/W\rfloor).
$$

Use the same integer edges for projection and cursor lookup.
Subtract the integer origin before converting a local offset to
a display coordinate. For $W>L$, use the original points at
their exact coordinates. Retain observed run boundaries in both
modes.
[Oscilloscope geometry](../../audio-oscilloscope/references/OSCILLOSCOPE_CONTRACT.md#display-projection)

For each channel and bucket, report the min and max of the
observed samples and the earliest position of each extremum.
Report the valid count and the valid pieces of the bucket. Mark
an empty bucket unavailable. A partial bucket's envelope shows
bounds of its observed samples. Keep a visible coverage cue if
the gap is smaller than a pixel.

For a connected trace, select the first, last, min, and max of
each observed piece within a bucket. Keep their original times,
remove duplicate positions, and sort the points in time.
Connect adjacent pieces when their observed support touches in
the same channel and epoch. Terminate a path at every gap.
Draw an isolated observed sample as a point. Keep separate
paths even when two endpoints map to one pixel.
For a lower-rate audio signal use the declared resampler.
For intersample peaks use the true-peak analysis.
[Jugel et al., M4](https://www.vldb.org/pvldb/vol7/p797-jugel.pdf) ·
[Resampling](../../audio-resampling/SKILL.md) ·
[True peak](../../audio-true-peak/SKILL.md)

## Spectral projection

Declare the source aperture, spectral statistic, units, and
cell model before rebinning. For disjoint, piecewise-constant
PSD cells, let $\Delta f_i$ be each valid cell's overlap
width with the requested band. Measure the width in hertz
on both linear and logarithmic displays.

$$
P_{\mathrm{cov}}=\sum_i S_i\Delta f_i,\qquad
B_{\mathrm{cov}}=\sum_i\Delta f_i,\qquad
\overline{S}_{\mathrm{cov}}=P_{\mathrm{cov}}/B_{\mathrm{cov}}.
$$

Density $S_i$ is in squared signal units per hertz. Integrated
power is in squared signal units. Report covered width and
requested width. Label a partial result with its covered
denominator. Require complete coverage for a full-band result.
Zero covered width gives unavailable power and mean density.
A valid zero-density cell contributes its width and zero power.

If the source gives bin power, divide by the declared cell
width to construct a constant density in that cell. Preserve
the assigned power at DC and Nyquist when their cells are
narrower than an interior cell. Use the source convention to
establish bin power and the cell edges. Keep the cell model
in the report.
[PSD calibration](../../audio-power-spectral-density/references/PSD_CALIBRATION.md) ·
[PSD integration and coverage](../../audio-fractional-octave-rta/references/FRACTIONAL_OCTAVE_RTA_CONTRACT.md#psd-integration-and-coverage)

Convert the resulting power or mean density with
$10\log_{10}(q/q_{\mathrm{ref}})$ and a positive reference in
the same units. An exact measured zero has level $-\infty$.
Record any display floor separately. Keep no-data cells
visible through remapping.
[STFT spectral ordinate](../../audio-spectrogram-waterfall/references/STFT_WATERFALL_CONTRACT.md#spectral-ordinate-and-visualization)

For each STFT result keep the analysis aperture, exact center,
and availability. Record any separate display slot. Overlap
between analysis frames repeats source samples. If aggregating
in time, state whether the result averages frame ordinates or
represents another duration-weighted measure. Use disjoint
display slots for a slot-coverage claim. Retain the original
analysis aperture for each contributing result, and mark
unavailable slots at their original positions.
[STFT frame geometry](../../audio-spectrogram-waterfall/references/STFT_WATERFALL_CONTRACT.md#frame-geometry)

## Verification

Use the waveform fixtures at multiple viewport widths. Check
the extrema, exact ticks, coverage, and path breaks. Check
which result the cursor and export return at a missing sample,
an observed zero, and a retained extremum. Check spectrogram
slots at a frame gap and unequal frequency-cell widths at a
band edge. Compare linear quantities before testing a dB
transfer.
[Validation cases](VALIDATION_CASES.md) ·
[Reference validation](../../audio-reference-validation/SKILL.md)

For pixel equivalence, compare raw and reduced segmented paths
with the target renderer. Hold viewport, device-pixel ratio,
stroke, clipping, interpolation, and antialiasing fixed.
Record the renderer configuration and which raster cases
passed. The coordinate and aggregation fixtures give geometry
and measurement evidence for that replay.

## Offline reference

[Reference](../scripts/reference_visualization_integrity.py) ·
[Regression checks](../../../tests/test_audio_visualization_integrity.py)

Supply an ordered observed capture track in one epoch and an
explicit viewport of up to 4,096 frames. Gaps between blocks
remain unavailable. Capture blocks supplied to this path
represent observed samples. Preserve synthetic or replacement
classification in the source data when using another tap.
The projection gives waveform buckets or original points,
plus connected runs. Query a bucket for an aggregate and query
a sample coordinate for the original channel vector.

For band projection, supply up to 1,024 ordered, disjoint
one-sided cells, their source channel and aperture, and the
requested band from DC through Nyquist. A missing cell value or
unrepresented interval reduces coverage. The result retains
the source cells and the clipped valid overlaps, indexed by
source cell. It gives covered power and covered mean density
with an explicit coverage state. Use complete coverage when
reporting a full-band value. The reference uses exact frame
ticks, widths, and linear powers for the supplied values.
The target application supplies rendering and frame-availability
evidence.
