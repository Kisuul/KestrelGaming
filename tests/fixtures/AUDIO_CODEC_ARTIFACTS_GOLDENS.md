# Audio codec artifacts goldens

[Executable checks](../test_audio_codec_artifacts_reference.py) ·
[Contract](../../skills/audio-codec-artifacts/references/CODEC_ARTIFACTS_CONTRACT.md)

## Portable support and residual fixtures

Use half-open intervals. In the large-origin cases, set
$O=2^{60}+17$. Delay is positive when the decoded event is
later than the source.

| Probe | Expected evidence |
| --- | --- |
| Put $x=(1/2,-1/4,0,1/8,5/8,0,-1/2,1/4)$ at $O$. Return $x[2:6]$ with two extra frames at each edge. Put the first valid decoded frame at $O+5$. | With delay $+3$, pair source $[O+2,O+6)$ and decoded $[O+5,O+9)$. The four residuals are zero. Delay $-3$ gives disjoint support. |
| Copy all eight source samples to a decoded span starting at $O-2$. | Delay $-2$ gives an eight-frame null. |
| Repeat $(1/4,0,-1/4,0)$ for 64 frames. Delay the periodic waveform one sample. | The unadjusted residual mean-square is $1/16$. One frame of advance gives an exact null over 63 pairs. Cosine correlation over $[-7,7]$ ties at $-7,-3,+1,+5$. |
| Move markers at 15 and 43 to 18 and 47. | The delays are three and four frames. A three-frame advance aligns the first marker. The second comparison retains a residual. |
| Set source sample 16 to $3/4$. Set decoded samples 15, 16 and 17 to $1/8,5/8,-1/16$. Use zero elsewhere. | Both peaks stay at 16. Residual mean-square is $1/256$ on $[12,16)$ and $1/1024$ on $[17,21)$. With unit full scale these are −24.0824 and −30.1030 dBFS. Source-relative error is unavailable in those silent windows. |
| At 48 kHz, use 64 frames of 6 and 12 kHz tones at amplitudes $1/8$ and $1/4$. Halve the 12 kHz amplitude in the decoded signal. Use rectangular windows. | In bands $[5625,6375)$ and $[11625,12375)$, select bins 8 and 16. The 6 kHz power stays $1/128$. The 12 kHz power drops from $1/32$ to $1/128$, or −6.0206 dB. |
| Use $(1/4,1/2,3/4,1)$ and $(1/2,1/4,1,3/4)$ with window weights $(1,0,1/2,0)$. Integrate DC through Nyquist. | The paired powers are $13/80$ and $2/5$. The window energy is $5/4$ for both signals. |
| Map 312 samples from 48 kHz to 44.1 kHz. | The position is $5733/20$ samples. The integer pairing reference requires an explicit grid mapping. |

## Window scaling fixtures

Use 48 kHz. Use an unpadded DFT for each case.

| Probe | Expected evidence |
| --- | --- |
| Compare $(2^{600},1)$ and $(0,1)$ with weights $(0,1)$. | Both weighted records equal $(0,1)$. The full-band powers are 1 and 1. DC and Nyquist each contribute $1/2$ to both. The change is 0 dB in all three bands. |
| Compare $(2^{600},1)$ on both sides with weights $(2^{-600},1)$. | Both weighted records equal $(1,1)$. The full-band and DC powers equal $2/(1+2^{-1200})$ on both sides, with 0 dB change. The Nyquist powers are zero. |
| Use a constant two-frame signal of amplitude $a$ on both sides and weights $(a,a)$. Run with $a=2^{800}$ and $a=2^{-800}$. | Both DC powers equal $a^2$. The products $a^2$ can exceed the exponent range of binary64, and the comparison still gives 0 dB. |
| Compare $(2^{600},1,-2^{600},0)$ and $(0,1,0,0)$ with unit weights. | DC retains the unit contribution after the large terms cancel. Both DC powers are $1/16$ and the change is 0 dB. |

## Codec timing fixtures

The synthetic tests use the timing below and small PCM windows.
They run with the standard library. The replay uses a 48 kHz
mono WAV of 48,000 frames, with exact normalized impulses
$+0.75$ at 12,000 and $-0.75$ at 36,000 and zero elsewhere.
[Replay settings](../../memory/projects/kisuul/kestrelgaming/handoffs/2026-11-26-audio-codec-artifacts-research-r01.md)

| Fixture | Full decode | Returned raw range | Presented raw range |
| --- | ---: | --- | --- |
| Opus, 20 ms frames in Ogg | 48,960 | $[312,48312)$ | $[312,48312)$ |
| AAC-LC in M4A | 49,152 | $[1024,49152)$ | $[1024,49024)$ |

A return for Opus at offset 11,998 maps to raw frame 12,310
and presented frame 11,998. A full decode window at raw
12,310 gives the same alignment. In the test for extra leading
skip, a return beginning at raw 624 leaves $[312,624)$
unavailable in the presentation. In the AAC tail test, eight
returned samples start at presentation offset 47,996. Four
pair with source samples and four fall outside presentation.

## Build-specific waveform observations

FFmpeg `7.1.5-0+deb13u1` read the two Ogg files as 48,000
returned frames each and AAC as 48,128 frames. The reference
matched both impulse positions in each replay and trimmed
the AAC comparison at 48,000. The native decoded waveform
levels below use residual support $[11760,12000)$ and
$[12001,12241)$ with unit full scale.

| Profile | Sample at 12,000 | Pre-event error (dBFS) | Post-event error (dBFS) |
| --- | ---: | ---: | ---: |
| Ogg Opus 24 kb/s | 0.582418 | −36.3182 | −37.5013 |
| Ogg Opus 96 kb/s | 0.617252 | −38.0299 | −37.2498 |
| M4A AAC-LC 64 kb/s | 0.557732 | −36.7923 | −36.3788 |

The local 96 kb/s packet fingerprint was
`4db05075e284a18764b0582bcaadb019eecc86a78f4aba8ea88df46602fdd641`
using ffprobe packet SHA-256 strings joined by LF with no
final LF. The native measurements match Gauge's replay to
the listed precision. Ven's packet fingerprint differed.
The cause remains unresolved. Freeze packet bytes, timing,
decoder build, and internal PCM format before setting
waveform tolerances.
[Gauge review](https://github.com/Kisuul/KestrelGaming/pull/55#pullrequestreview-6072720516)
