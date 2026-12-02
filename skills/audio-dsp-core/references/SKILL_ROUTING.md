# Audio skill guide

The [DSP core](../SKILL.md) defines measurement rules for work that spans
the signal path. Start with the skill that answers the current question.
Follow a second link when its condition applies. Carry the tap, channels,
clock, sample interval, units, reference, and validity into the next
procedure.

## Input, timing, and processing

| Task | Start with | Follow when needed |
| --- | --- | --- |
| Interpret raw PCM codes, packing, or interleaving | [Sample formats](../../audio-sample-formats/SKILL.md) | Use [channel mapping](../../audio-channel-mapping/SKILL.md) for speaker labels and routes or [resampling](../../audio-resampling/SKILL.md) to change the sample rate. |
| Map sample positions across seeks, resets, or device clocks | [Timebase synchronization](../../audio-timebase-sync/SKILL.md) | Use [analysis provenance](../../audio-analysis-provenance/SKILL.md) to trace an exported result back to the source interval and processing stages. |
| Playback continues while the analysis worker misses frames | [Real-time integration](../../audio-realtime-integration/SKILL.md) | Use [stream buffering](../../audio-stream-buffering/SKILL.md) to trace queue ownership or loss. Use [visualization integrity](../../audio-visualization-integrity/SKILL.md) to show the resulting gaps. |
| Playback repeats, supplies silence, or appears to lose source samples | [Dropout detection](../../audio-dropout-detection/SKILL.md) | Use [real-time integration](../../audio-realtime-integration/SKILL.md) to check callback deadlines and worker delivery. Use [timebase synchronization](../../audio-timebase-sync/SKILL.md) to reconcile source and presentation positions. |
| A file gives different results after chunking, cropping, or restart | [Offline analysis](../../audio-offline-analysis/SKILL.md) | Use [timebase synchronization](../../audio-timebase-sync/SKILL.md) for absolute positions or [RMS and crest factor](../../audio-rms-crest-factor/SKILL.md) to check the definition of record-wide RMS. |
| Encoder delay, Opus pre-skip, or decoder trimming shifts a comparison | [Codec artifacts](../../audio-codec-artifacts/SKILL.md) | Use [cross-correlation](../../audio-cross-correlation/SKILL.md) to check for residual lag after mapping both signals to their presentation intervals. |
| Design or verify a FIR or IIR response | [Filter design](../../audio-filter-design/SKILL.md) | Use [group delay](../../audio-group-delay/SKILL.md) for frequency-dependent timing or [resampling](../../audio-resampling/SKILL.md) for conversion clocks and anti-alias filtering. |

## Spectra and displays

| Task | Start with | Follow when needed |
| --- | --- | --- |
| Calibrate amplitude for a tone in a single spectrum | [FFT amplitude spectrum](../../audio-fft-spectrum/SKILL.md) | Use [window functions](../../audio-window-functions/SKILL.md) for coherent gain and leakage. Use [harmonic analysis](../../audio-harmonic-analysis/SKILL.md) to match peaks to a supplied fundamental. |
| Check why a band-power estimate changes with FFT settings | [Power spectral density](../../audio-power-spectral-density/SKILL.md) | Use [window functions](../../audio-window-functions/SKILL.md) for window energy and leakage or [fractional-octave RTA](../../audio-fractional-octave-rta/SKILL.md) for specified band geometry and coverage. |
| Use different observation lengths for bass and treble | [Multiresolution spectrum](../../audio-multiresolution-spectrum/SKILL.md) | Use [power spectral density](../../audio-power-spectral-density/SKILL.md) to calibrate each profile or [spectrogram and waterfall](../../audio-spectrogram-waterfall/SKILL.md) for the timing and display of each profile's history. |
| Show a time-frequency history with reliable frame timestamps | [Spectrogram and waterfall](../../audio-spectrogram-waterfall/SKILL.md) | Use [visualization integrity](../../audio-visualization-integrity/SKILL.md) for gap, cursor, and zoom behavior. Use [color scale design](../../audio-color-scale-design/SKILL.md) for comparable ranges and visible data states. |
| Preserve real sample extrema in a waveform view | [Oscilloscope](../../audio-oscilloscope/SKILL.md) | Use [scope triggering](../../audio-scope-triggering/SKILL.md) for edge qualification and pre/post-trigger capture. Use [visualization integrity](../../audio-visualization-integrity/SKILL.md) for viewport and cursor behavior. |
| Inspect the shape or orientation of a two-channel trace | [Vectorscope](../../audio-vectorscope/SKILL.md) | Use [stereo correlation](../../audio-stereo-correlation/SKILL.md) to quantify zero-lag similarity and verify a suspected problem in the actual mono fold-down. |
| Measure spectral shape or change between adjacent frames | [Spectral descriptors](../../audio-spectral-descriptors/SKILL.md) | Use [cepstral analysis](../../audio-cepstral-analysis/SKILL.md) with FFT magnitudes when the question concerns a log-magnitude envelope or candidate periodicities in the cepstrum. |

## Levels and meters

| Task | Start with | Follow when needed |
| --- | --- | --- |
| Report the largest recorded sample and its position | [Sample peak](../../audio-sample-peak/SKILL.md) | Use [true peak](../../audio-true-peak/SKILL.md) for reconstructed overshoot between samples. Use [clipping detection](../../audio-clipping-detection/SKILL.md) to locate rail contacts, plateaus, or reference exceedances. |
| Overshoot appears only after reconstruction | [True peak](../../audio-true-peak/SKILL.md) | Use [sample peak](../../audio-sample-peak/SKILL.md) to report the recorded maximum alongside it. The finite-buffer true-peak reference is experimental. |
| Locate flat runs at the PCM rails or float reference exceedances | [Clipping detection](../../audio-clipping-detection/SKILL.md) | Use [sample peak](../../audio-sample-peak/SKILL.md) if you also need the largest excursion and its position. |
| Report RMS level or peak-to-RMS ratio | [RMS and crest factor](../../audio-rms-crest-factor/SKILL.md) | Use [envelope dynamics](../../audio-envelope-dynamics/SKILL.md) for attack/release time constants, channel linking, or detector and gain-control behavior. |
| Measure programme loudness in LUFS or LKFS | [Programme loudness](../../audio-program-loudness/SKILL.md) | Use [channel mapping](../../audio-channel-mapping/SKILL.md) if the channel bed is unclear. Use [loudness range](../../audio-loudness-range/SKILL.md) for the gated distribution of short-term levels. |
| Verify a named legacy meter profile | [VU metering](../../audio-vu-metering/SKILL.md) for mean-rectified indication or [PPM metering](../../audio-ppm-metering/SKILL.md) for quasi-peak burst and return behavior | Use [sample peak](../../audio-sample-peak/SKILL.md) if the comparison also needs digital maxima. |
| Measure airborne SPL, weighted Leq, or Fast/Slow maxima | [SPL metering](../../audio-spl-metering/SKILL.md) | Use [microphone calibration](../../audio-microphone-calibration/SKILL.md) if the conversion to pascals is missing or suspect. Use [measurement uncertainty](../../audio-measurement-uncertainty/SKILL.md) to report calibration and repeatability contributions. |

## Channels, alignment, and acoustic measurements

| Task | Start with | Follow when needed |
| --- | --- | --- |
| Diagnose stereo width, Side gain, or cancellation under a mono fold | [Mid/Side analysis](../../audio-mid-side-analysis/SKILL.md) | Use [stereo correlation](../../audio-stereo-correlation/SKILL.md) for a zero-lag summary or [phase and coherence](../../audio-phase-coherence/SKILL.md) for frequency-dependent evidence. |
| Estimate a signed sample delay or distinguish tied peaks | [Cross-correlation](../../audio-cross-correlation/SKILL.md) | Use [loopback latency](../../audio-loopback-latency/SKILL.md) for probe returns between named taps or [phase and coherence](../../audio-phase-coherence/SKILL.md) for agreement by frequency. |
| Measure complex gain from a reference tap to a response tap | [Transfer response](../../audio-transfer-response/SKILL.md) | Use [phase and coherence](../../audio-phase-coherence/SKILL.md) to check paired segment support and coherent bands. Use [group delay](../../audio-group-delay/SKILL.md) for qualified phase slopes. |
| Recover an impulse response or identify the direct arrival | [Impulse response](../../audio-impulse-response/SKILL.md) | Use [room acoustics](../../audio-room-acoustics/SKILL.md) for decay and early/late energy or [loopback latency](../../audio-loopback-latency/SKILL.md) for elapsed time between taps. |
| Align two speaker paths around a crossover | [Speaker alignment](../../audio-speaker-alignment/SKILL.md) | Use [transfer response](../../audio-transfer-response/SKILL.md) for individual complex responses or [impulse response](../../audio-impulse-response/SKILL.md) to examine arrivals. |
| Estimate where a sound came from using synchronized microphones | [Spatial localization](../../audio-spatial-localization/SKILL.md) | Use [cross-correlation](../../audio-cross-correlation/SKILL.md) to estimate pair delays on the common sample clock. |
| Check a surround fold-down, LFE contribution, or bass routing | [Surround analysis](../../audio-surround-analysis/SKILL.md) | Use [channel mapping](../../audio-channel-mapping/SKILL.md) to verify speaker labels and matrix routes. |

## Distortion, noise, and evidence

| Task | Start with | Follow when needed |
| --- | --- | --- |
| Measure single-tone harmonics or residual power | [THD and THD+N](../../audio-thd-thdn/SKILL.md) | Use [intermodulation](../../audio-intermodulation/SKILL.md) for two-tone mixed products or [noise, SNR, and SINAD](../../audio-noise-snr-sinad/SKILL.md) for quiet-input noise and explicitly defined signal/residual ratios. |
| Generate a known tone, impulse, noise record, or sweep | [Test signals](../../audio-test-signals/SKILL.md) | Use [DSP test fixtures](../../audio-dsp-test-fixtures/SKILL.md) for reusable, sample-timed vectors and block-split checks. |
| Check a measurement against an independent result | [Reference validation](../../audio-reference-validation/SKILL.md) | Use [numerical stability](../../audio-numerical-stability/SKILL.md) to diagnose arithmetic range or precision. Use [measurement uncertainty](../../audio-measurement-uncertainty/SKILL.md) for a budget tied to the measurement conditions. |

## Events, music, speech, and perception

| Task | Start with | Follow when needed |
| --- | --- | --- |
| Find attacks and relate them to the beat | [Onset detection](../../audio-onset-detection/SKILL.md) | Use [beat tracking](../../audio-beat-tracking/SKILL.md) to estimate the beat grid. Use [rhythm analysis](../../audio-rhythm-analysis/SKILL.md) for event positions, subdivisions, or swing relative to that grid. |
| Detect a cut or a change between feature regimes | [Event segmentation](../../audio-event-segmentation/SKILL.md) | Use [temporal fusion](../../audio-temporal-fusion/SKILL.md) to associate estimates of the same event across detectors or taps. |
| Estimate one fundamental frequency from PCM | [Pitch tracking](../../audio-pitch-tracking/SKILL.md) | Use [tuning analysis](../../audio-tuning-analysis/SKILL.md) to estimate a tuning offset from qualified pitches. Use [chroma and harmony](../../audio-chroma-harmony/SKILL.md) for pitch-class power and triad candidates. |
| Locate target speech and check observed coverage | [Voice activity](../../audio-voice-activity/SKILL.md) | Use [formant analysis](../../audio-formant-analysis/SKILL.md) for resonances on qualified frames or [speech intelligibility](../../audio-speech-intelligibility/SKILL.md) to measure what listeners or a recognizer can recover. |
| Evaluate labels or tags for audio clips | [Sound classification](../../audio-sound-classification/SKILL.md) | Use [event segmentation](../../audio-event-segmentation/SKILL.md) if the task also needs feature-change boundaries on the sample clock. |
| Evaluate whether stems recover the intended sources | [Source separation](../../audio-source-separation/SKILL.md) | Use [denoising evaluation](../../audio-denoising-evaluation/SKILL.md) for an enhancement test that compares target loss and residual interference with the unprocessed input. |
| Compare perceived quality of an audio output | [Perceptual quality](../../audio-perceptual-quality/SKILL.md) | Use [psychoacoustics](../../audio-psychoacoustics/SKILL.md) for calibrated audibility or masking evidence and [speech intelligibility](../../audio-speech-intelligibility/SKILL.md) for speech recovery. |
