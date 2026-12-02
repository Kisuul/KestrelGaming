# Audio codec artifacts contract

[Presentation timing](#presentation-timing) ·
[Alignment and support](#alignment-and-support) ·
[Residual and peak evidence](#residual-and-peak-evidence) ·
[Band evidence](#band-evidence) ·
[Attribution](#attribution)

## Presentation timing

Record the source identity, tap, PCM units and scale, sample
clock, channel map, codec and container, encoder and decoder
builds and options, internal decoder sample format, and packet
handling. Use the original presentation timing as evidence.
A wider output format preserves earlier quantization.

Use three half-open intervals in raw decoded frame offsets.
The first covers the full packet decode. The second describes
the intended presentation. The third describes the frames
returned by the decode path. A supplied PCM window can cover a
subinterval of the returned frames. Locate it by its offset
within that returned buffer.

Map raw offset $p$ to presentation index $t+(p-h)$, where
$h$ is the start of the intended raw presentation and $t$ is
its index on the verified comparison clock. Use the intersection
of the supplied window and the presentation. Preserve raw
frames outside it. If the decoder returned only part of the
presentation, keep the unavailable range at its original
position. For example, a decode missing 312 more leading
frames starts at $t+312$ on the declared grid.

- For Ogg Opus, use the 48 kHz granule and pre-skip units.
  The PCM boundary position is granule position minus
  pre-skip. Read the start position as well as the final
  granule. Map to the comparison rate exactly. Use remaining
  trim after checking the decoder output.
  [RFC 7845, §§4.2–4.5](https://www.rfc-editor.org/rfc/rfc7845.html#section-4.2)
- For MP4 audio, map the edit from movie and media timescales.
  Use the end of presentation when decoded PCM extends beyond
  the intended interval. Record both lengths.
  [MP4 audio edit lists](https://developer.apple.com/documentation/quicktime-file-format/using_track_structures_to_represent_encode_delay_explictly)

## Alignment and support

Use a verified common clock, epoch, rate and amplitude scale.
Select channel IDs explicitly. Record the unadjusted result
and the effect of any gain match, channel conversion, resampling,
or timing correction. The reference pairs integer positions.
Resolve fractional positions on a declared grid before pairing.

Let the source cover $[x_0,x_1)$, and let valid decoded PCM
cover $[y_0,y_1)$ on the presentation clock. Let $d$ be the
remaining verified delay in frames. Positive $d$ means the
decoded event is later. Compute

$$
S=[x_0,x_1)\cap[y_0-d,y_1-d),\qquad r[n]=y[n+d]-x[n],\quad n\in S.
$$

Keep $S$, its paired decoded interval $S+d$, and unpaired
parts of both spans. Use complete windows inside $S$ for
local measurements. Report an empty intersection or an
incomplete request as unavailable. Split at gaps or clock
resets. Use concealment metadata to identify replacement
samples before interpreting a residual as codec distortion.
[Timebase contract](../../audio-timebase-sync/references/TIMEBASE_CONTRACT.md) ·
[Dropout evidence](../../audio-dropout-detection/references/DROPOUT_DETECTION_CONTRACT.md)

Check the sign on a distinctive known-offset control. Inspect
the lag support and any tied maxima in repeated material.
Check timing at two or more locations when drift is possible.
Resolve changing delay with calibrated clock evidence.
[Cross-correlation contract](../../audio-cross-correlation/references/CROSS_CORRELATION_CONTRACT.md)

## Residual and peak evidence

Report mean-square $P_r=\sum r[n]^2/N$ over the paired
window. Include the source and decoded mean-square values.
Use $P_r/P_x$ only when source power $P_x$ is positive. If
the source window is silent, retain the absolute error power
and leave the relative ratio unavailable. Use
$10\log_{10}(P_r/A_{FS}^2)$ for dBFS when the full-scale
amplitude $A_{FS}$ is declared. Exact zero power is minus
infinity dBFS in that case.

Measure signed peak values and sample positions in each paired
window. The reference selects the first equal absolute peak.
It reports no peak position for exact silence. It retains the
decoded peak on the decoded presentation grid. Subtract $d$
from that index to inspect the corrected position. Compare
complete pre-event, event and post-event windows when checking
the spread of an attack. Keep the event marker and window
bounds with each result.
[RMS and peak conventions](../../audio-rms-crest-factor/SKILL.md)

## Band evidence

Use identical windows, FFT sizes, sample rates, and one-sided
PSD conventions. Integrate bin power as density times bin
width. Form the windowed samples $z_n=w_n x_n$ first.
Normalize the power of both records with the same window
energy $E_w=\sum_n w_n^2$. Use exact arithmetic for the
window products and power sums in the offline reference.

Select exact bin centers in the half-open band $[f_0,f_1)$.
A band ending at Nyquist includes the Nyquist bin if
present. An empty bin set has unavailable power. For
selected bins, sum $m_k|Z_k|^2/(N_{\mathrm{FFT}} E_w)$,
where $Z_k$ is the windowed DFT and $m_k$ is one at DC and
Nyquist and two elsewhere. For all bins, use the equivalent
Parseval result $\sum_n z_n^2/E_w$. The partial-band DFT
uses binary64 roots with exact sums of their represented
values. Root accuracy limits small spectral terms near
cancellation. Report both band powers and
$10\log_{10}(P_y/P_x)$ when $P_x$ is positive.
[PSD calibration](../../audio-power-spectral-density/references/PSD_CALIBRATION.md) ·
[DFT conventions](../../audio-phase-coherence/references/PHASE_COHERENCE_CONTRACT.md)

## Attribution

Use the lossless control to check the comparison path. Compare
the same source with one encoder change at a time. Inspect
the expected bandwidth, rate conversion, source peak and
transport evidence before assigning a cause. For waveform
tolerances, freeze the encoded packets, timing metadata,
decoder build, and internal PCM format. Use aligned,
level-matched listening on representative material for
subjective claims.
[Clipping evidence](../../audio-clipping-detection/SKILL.md) ·
[ITU-R BS.1116-3](https://www.itu.int/rec/R-REC-BS.1116-3-201502-I/en) ·
[ITU-R BS.1534-3](https://www.itu.int/rec/R-REC-BS.1534-3-201510-I/en)

The [offline reference](../scripts/reference_codec_artifacts.py)
uses `DecodeTiming` and `DecodedWindow` for trusted metadata
and returned PCM. Pair them with an accepted `CaptureWindow`
using `align_codec_capture`. Inspect both supports, the trim,
and the delay. Call `measure_residual` or `measure_band_power`
on a complete paired window. Each capture accepts up to eight
channels and 1,024 frames. Each comparison selects one channel
pair. Full decode counts are metadata and can exceed the
window limit. The reference uses exact frame positions and
residual powers from the supplied values. Keep the
oscilloscope, dropout, RMS, timebase, phase coherence, and
PSD script directories on the import path.
[Fixture values](../../../tests/fixtures/AUDIO_CODEC_ARTIFACTS_GOLDENS.md)
