# Skill catalog

These are reusable Kestrel procedures, stored centrally. Read the description and
load only the matching `SKILL.md`. They depend on the surrounding repository and
are not standalone installed host plugins.

Use the [audio skill guide](audio-dsp-core/references/SKILL_ROUTING.md)
to choose an audio skill by task and find relevant follow-ups. See the
[audio curriculum ledger](../memory/projects/kisuul/kestrelgaming/handoffs/2026-11-17-audio-curriculum-status-r01.md)
for the numbered DSP inventory and pack review.

| Skill | Trigger |
| --- | --- |
| [kestrel-recall](kestrel-recall/SKILL.md) | Begin or resume a project task; retrieve relevant shared context |
| [kestrel-remember](kestrel-remember/SKILL.md) | Save a useful lesson, decision, project profile, or resumable handoff |
| [kestrel-html-conformance](kestrel-html-conformance/SKILL.md) | Lesson 1: create, edit, generate, or ship HTML; validate final artifacts with the official Nu Html Checker and require a verified zero-error gate |
| [audio-dsp-core](audio-dsp-core/SKILL.md) | Architect or harden audio-analysis data paths, FFT input preparation, energy detection, timing, and measurement contracts; verify with deterministic fixtures |
| [audio-window-functions](audio-window-functions/SKILL.md) | Select and calibrate FFT/STFT windows, including coherent gain, ENBW, leakage, periodicity and verification |
| [audio-fft-spectrum](audio-fft-spectrum/SKILL.md) | Build and audit amplitude spectra, calibrated frequency bins, one-sided FFT scaling, and analytic reference tests |
| [audio-harmonic-analysis](audio-harmonic-analysis/SKILL.md) | Measure FFT peak candidates and match them to a supplied fundamental. Check frequency error, resolution, and gate coverage. |
| [audio-pitch-tracking](audio-pitch-tracking/SKILL.md) | Estimate monophonic pitch from fixed-support lag differences. Diagnose voicing, octave ambiguity, band edges, and sample timing. |
| [audio-tuning-analysis](audio-tuning-analysis/SKILL.md) | Estimate a shared 12-TET tuning offset and measure labeled notes. Check circular residues, note weights, partial bias, and rate calibration. |
| [audio-chroma-harmony](audio-chroma-harmony/SKILL.md) | Fold calibrated power into pitch classes and rank triads. Check tuning, ambiguous labels, bass, and frame readiness. |
| [audio-event-segmentation](audio-event-segmentation/SKILL.md) | Find cuts with two-sided feature changes. Check peak readiness, gaps, coverage, and boundary accuracy. |
| [audio-temporal-fusion](audio-temporal-fusion/SKILL.md) | Associate compatible audio events on one clock. Check fractional gates, coverage, and decision readiness. |
| [audio-test-signals](audio-test-signals/SKILL.md) | Generate and verify clocked tones, impulses, mixtures, and sweeps. Check phase, headroom, and response tails. |
| [audio-thd-thdn](audio-thd-thdn/SKILL.md) | Measure harmonic and residual power. Check fundamental rejection, bin assignment, and ratio references. |
| [audio-intermodulation](audio-intermodulation/SKILL.md) | Measure two-tone mixed products and diagnose aliases, shared bins, and carrier references. |
| [audio-noise-snr-sinad](audio-noise-snr-sinad/SKILL.md) | Integrate quiet noise and driven residuals. Check bands, spur membership, signal references, and quantizer assumptions. |
| [audio-power-spectral-density](audio-power-spectral-density/SKILL.md) | Estimate and verify power density, window-energy normalization, Welch averaging, and Parseval integration |
| [audio-spectral-descriptors](audio-spectral-descriptors/SKILL.md) | Measure calibrated PSD shape and adjacent-frame flux. Diagnose gain, band selection, and timing errors. |
| [audio-cepstral-analysis](audio-cepstral-analysis/SKILL.md) | Analyze a real cepstrum and liftered log-magnitude envelope. Check FFT parity, spectral nulls, and quefrency evidence. |
| [audio-oscilloscope](audio-oscilloscope/SKILL.md) | Capture aligned PCM windows on the sample clock and retain signed transient extrema in display columns. |
| [audio-scope-triggering](audio-scope-triggering/SKILL.md) | Qualify PCM edges, report holdoff and single-shot decisions, and complete exact pretrigger and posttrigger spans. |
| [audio-vectorscope](audio-vectorscope/SKILL.md) | Project aligned stereo pairs with declared axes and diagnose trace shape, scale, and point selection. |
| [audio-stereo-correlation](audio-stereo-correlation/SKILL.md) | Measure signed stereo correlation on aligned PCM and verify suspected loss in the mono fold-down. |
| [audio-rms-crest-factor](audio-rms-crest-factor/SKILL.md) | Measure RMS, mean-square level, sample-peak-to-RMS ratio, and channel/silence semantics |
| [audio-spectrogram-waterfall](audio-spectrogram-waterfall/SKILL.md) | Build sample-timed STFT histories, calibrated heatmaps, bounded waterfall rendering, and synthetic ridge/impulse fixtures |
| [audio-sample-peak](audio-sample-peak/SKILL.md) | Implement channel-specific sample peaks, timestamps, rolling holds, program peaks and reference threshold diagnostics |
| [audio-true-peak](audio-true-peak/SKILL.md) | Analyze intersample reconstruction, boundary error, oversampling and BS.1770-5 evidence; experimental reference only |
| [audio-clipping-detection](audio-clipping-detection/SKILL.md) | Measure per-channel rail contacts, plateau runs, and float reference exceedances with exact sample support. |
| [audio-dsp-test-fixtures](audio-dsp-test-fixtures/SKILL.md) | Generate reproducible sample-timed audio vectors, test metamorphic and callback invariants, and check independent DSP references |
| [audio-timebase-sync](audio-timebase-sync/SKILL.md) | Keep sample-frame time exact across blocks, gap/seek epochs, fractional rate mapping and external capture/playback/UI clock anchors |
| [audio-sample-formats](audio-sample-formats/SKILL.md) | Decode, encode and verify bounded raw PCM integer/float formats, channel layouts, valid-bit packing, scaling, quantization and byte order |
| [audio-resampling](audio-resampling/SKILL.md) | Rational audio sample-rate conversion with anti-alias FIR, group delay, exact output clocks, stream epochs, boundaries and independent fixtures |
| [audio-channel-mapping](audio-channel-mapping/SKILL.md) | Identify WAVE speaker/unknown/Mid-Side layouts, use exact rational routing matrices, flag gain/loss, and protect sample-clock continuity |
| [audio-mid-side-analysis](audio-mid-side-analysis/SKILL.md) | Measure aligned stereo Mid and Side. Check polarity, Side gain, delivered mono, and band cancellation. |
| [audio-phase-coherence](audio-phase-coherence/SKILL.md) | Measure Welch phase and coherence on paired PCM. Check delay, polarity, segment support, and band cancellation. |
| [audio-cross-correlation](audio-cross-correlation/SKILL.md) | Estimate signed PCM delay with exact overlap support. Check polarity, tied peaks, and clock alignment. |
| [audio-filter-design](audio-filter-design/SKILL.md) | Choose and verify FIR/IIR filters, band specifications, group delay, SOS stability, coefficient quantization and streaming state |
| [audio-group-delay](audio-group-delay/SKILL.md) | Measure filter derivatives and qualified transfer slopes. Check time offsets, spectral nulls, phase branches, and aperture. |
| [audio-transfer-response](audio-transfer-response/SKILL.md) | Measure paired H1 and H2 response. Check excitation, noise location, nulls, and delay sign. |
| [audio-dropout-detection](audio-dropout-detection/SKILL.md) | Audit missing source frames, playout provenance, and quiet intervals with exact timing. |
| [audio-codec-artifacts](audio-codec-artifacts/SKILL.md) | Audit codec presentation timing, aligned PCM residuals, transient spread, and band power. |
| [audio-onset-detection](audio-onset-detection/SKILL.md) | Detect onsets from spectral flux and RMS rise. Audit peak estimates, data readiness, and event matching. |
| [audio-beat-tracking](audio-beat-tracking/SKILL.md) | Rank tempos and align beats from clocked novelty. Check metrical ambiguity, phase, quiet spans, and timing. |
| [audio-rhythm-analysis](audio-rhythm-analysis/SKILL.md) | Measure inter-onset intervals, beat phase, subdivision residuals, and labelled swing. Audit support and ambiguity. |
| [audio-stream-buffering](audio-stream-buffering/SKILL.md) | Design frame-indexed rings, producer-consumer buffering, overflow/underrun recovery, latency, epoch continuity and independent FIFO verification |
| [audio-analysis-provenance](audio-analysis-provenance/SKILL.md) | Preserve source-to-DSP-to-visualization lineage, sample timebases, explicit gaps, units, uncertainty and honest content digest claims |
| [audio-numerical-stability](audio-numerical-stability/SKILL.md) | Diagnose audio finite-arithmetic errors in RMS, FFT, PSD, Welch, ENBW, quantization and IIR poles; verify portable mathematical remedies with independent extreme-input fixtures |
| [audio-vu-metering](audio-vu-metering/SKILL.md) | Calibrate and verify VU-style mean-rectified indication, 300 ms second-order needle ballistics, analog/digital alignment, sample clocks and distinct peak/RMS/loudness semantics |
| [audio-ppm-metering](audio-ppm-metering/SKILL.md) | Distinguish historic PPM profiles from VU/true peak/loudness; verify published EBU Type IIb burst/return tests and explicitly reject unearned full standard conformance |
| [audio-program-loudness](audio-program-loudness/SKILL.md) | BS.1770 programme LUFS/LKFS, EBU R 128 delivery analysis, M/S windows and two-stage integrated gating for labeled channel beds |
| [audio-spl-metering](audio-spl-metering/SKILL.md) | Calibrated airborne pressure, A/C/Z weighting, Leq with interval coverage, Fast/Slow maxima, and sample peaks |
| [audio-microphone-calibration](audio-microphone-calibration/SKILL.md) | Qualify a microphone and tap for pressure conversion. Check gain drift, field response, and uncertainty. |
| [audio-impulse-response](audio-impulse-response/SKILL.md) | Measure a clocked impulse response. Check capture support, excitation nulls, and first and strongest arrivals. |
| [audio-room-acoustics](audio-room-acoustics/SKILL.md) | Estimate room decay and early energy from a band-filtered impulse response. Check position, tail, noise, and cutoff timing. |
| [audio-speaker-alignment](audio-speaker-alignment/SKILL.md) | Compare two measured crossover paths on shared timing and support. Check delay, gain, polarity, and the measured combined response. |
| [audio-spatial-localization](audio-spatial-localization/SKILL.md) | Fit acoustic source locations or directions to synchronized microphone pair delays. Check bounds, support, and ambiguity. |
| [audio-surround-analysis](audio-surround-analysis/SKILL.md) | Audit labeled surround routes, fold-down headroom, summed power, and separate LFE and main-bass contributions. |
| [audio-loopback-latency](audio-loopback-latency/SKILL.md) | Measure clocked probe returns between named taps. Check first and strongest arrivals, capture support, and repeated timing. |
| [audio-voice-activity](audio-voice-activity/SKILL.md) | Confirm and score target speech intervals. Check evidence readiness, gaps, and error rates over common observed time. |
| [audio-formant-analysis](audio-formant-analysis/SKILL.md) | Check LPC poles, damping bandwidths, and speech-envelope candidates on qualified frames. |
| [audio-speech-intelligibility](audio-speech-intelligibility/SKILL.md) | Choose intelligibility evidence. Check recognizer errors, paired support, and modulation transfer. |
| [audio-perceptual-quality](audio-perceptual-quality/SKILL.md) | Choose a listening method or predictor. Check paired error windows, downmix power, and rating weights. |
| [audio-psychoacoustics](audio-psychoacoustics/SKILL.md) | Distinguish calibrated levels and perceptual models. Check auditory bandwidth, filter-weighted noise, and SNR. |
| [audio-sound-classification](audio-sound-classification/SKILL.md) | Define annotation support and audit source splits. Score clip-level classifications with F1 and average precision. |
| [audio-source-separation](audio-source-separation/SKILL.md) | Qualify stems and mixture support. Check source identity, SI-SDR, gain, and raw reconstruction. |
| [audio-denoising-evaluation](audio-denoising-evaluation/SKILL.md) | Compare noise reduction with target loss, residual distortion, delay, and perceptual evidence. |
| [audio-reference-validation](audio-reference-validation/SKILL.md) | Choose independent measurement evidence and report the first divergence in support, scale, or output values. |
| [audio-measurement-uncertainty](audio-measurement-uncertainty/SKILL.md) | Build audio uncertainty budgets with shared calibration, signed sensitivities, covariance, and coverage. |
| [audio-visualization-integrity](audio-visualization-integrity/SKILL.md) | Preserve waveform extrema, gap support, cursor coordinates, and linear power through display projection. |
| [audio-color-scale-design](audio-color-scale-design/SKILL.md) | Choose audio palette mappings and shared ranges. Preserve data states and check adjacent-color contrast. |
| [audio-realtime-integration](audio-realtime-integration/SKILL.md) | Budget callback deadlines and bound analysis handoffs. Verify source gaps and terminal delivery coverage. |
| [audio-offline-analysis](audio-offline-analysis/SKILL.md) | Preserve record support through chunking, crops, filter tails, restart, and record-wide reductions. |
| [audio-loudness-range](audio-loudness-range/SKILL.md) | EBU Tech 3342 programme LRA, gated short-term distributions, percentiles, timing and fixture verification |
| [audio-envelope-dynamics](audio-envelope-dynamics/SKILL.md) | Select and verify attack/release amplitude and RMS envelopes, explicit time constants, per-channel linking, and compressor/expander gain-reduction control |
| [audio-fractional-octave-rta](audio-fractional-octave-rta/SKILL.md) | Measure octave and fractional-octave band power with IEC base-10 geometry, Welch integration, per-channel levels, and explicit frequency coverage |
| [audio-multiresolution-spectrum](audio-multiresolution-spectrum/SKILL.md) | Engineer parallel STFT profiles with calibrated PSD, exact common-end timing, and deterministic frequency selection |

## Core mathematics (independent curriculum)

Load **only** the relevant module; consult [the mathematics curriculum](../docs/MATH_CURRICULUM.md) for dependencies, assumptions, and the implemented conditional audio-to-math routing. Audio skills retain their measurement and calibration contracts.

| Skill | Trigger |
| --- | --- |
| [math-numerical-analysis](math-numerical-analysis/SKILL.md) | Floating point, error budgets, cancellation, overflow, conditioning and precision |
| [math-verification](math-verification/SKILL.md) | Independent numerical oracles, analytic fixtures, invariants, error bounds and regression evidence |
| [math-dimensional-analysis](math-dimensional-analysis/SKILL.md) | Physical quantities, units, rates, scaling, sample time and dimensional consistency |
| [math-linear-algebra](math-linear-algebra/SKILL.md) | Vectors, matrix operations, coordinate transforms, solves and conditioning |
| [math-complex-numbers](math-complex-numbers/SKILL.md) | Complex arithmetic, polar representations, conjugates, Euler exponentials and phasors |
| [math-probability-statistics](math-probability-statistics/SKILL.md) | Sampling, estimators, distributions, variability and uncertainty |


## PixiJS v8 — official upstream skill package

For PixiJS tasks, **load [pixijs](pixijs/SKILL.md) first**; it routes to the specialized modules below. Load only the modules relevant to the task. These are PixiJS-framework skills, not general JavaScript/TypeScript training. Kestrel's HTML validation and mathematics skills remain applicable. Source revision, license, and update procedure: [PixiJS upstream provenance](../third_party/pixijs-skills/UPSTREAM.md).

| Skill | Trigger |
| --- | --- |
| [pixijs](pixijs/SKILL.md) | Router: use first for any PixiJS v8 task |
| [pixijs-accessibility](pixijs-accessibility/SKILL.md) | Keyboard interaction, screen readers, accessible canvas |
| [pixijs-application](pixijs-application/SKILL.md) | Initialize, resize, run, and destroy Application |
| [pixijs-assets](pixijs-assets/SKILL.md) | Load images, manifests, fonts, spritesheets, and other assets |
| [pixijs-blend-modes](pixijs-blend-modes/SKILL.md) | Compositing and advanced blend modes |
| [pixijs-color](pixijs-color/SKILL.md) | Color parsing, conversion, tint, and premultiplication |
| [pixijs-core-concepts](pixijs-core-concepts/SKILL.md) | Rendering pipeline, render targets, and renderer choices |
| [pixijs-create](pixijs-create/SKILL.md) | Set up new PixiJS applications and TypeScript projects |
| [pixijs-custom-rendering](pixijs-custom-rendering/SKILL.md) | Shaders, uniforms, custom filters, and GPU rendering |
| [pixijs-environments](pixijs-environments/SKILL.md) | Workers, SSR, Node, CSP, and runtime environments |
| [pixijs-events](pixijs-events/SKILL.md) | Pointer/touch/wheel input, dragging, and hit areas |
| [pixijs-filters](pixijs-filters/SKILL.md) | Image effects and filter chains |
| [pixijs-html-source](pixijs-html-source/SKILL.md) | Experimental rendering of live HTML sources |
| [pixijs-math](pixijs-math/SKILL.md) | PixiJS geometry, transforms, coordinates, and hit testing |
| [pixijs-migration-v8](pixijs-migration-v8/SKILL.md) | Upgrade PixiJS v7 code to v8 |
| [pixijs-performance](pixijs-performance/SKILL.md) | Frame pacing, GPU memory, pooling, and profiling |
| [pixijs-scene-container](pixijs-scene-container/SKILL.md) | Container hierarchies, transforms, and bounds |
| [pixijs-scene-core-concepts](pixijs-scene-core-concepts/SKILL.md) | Scene graph, masks, groups, layers, and culling |
| [pixijs-scene-dom-container](pixijs-scene-dom-container/SKILL.md) | HTML overlays and DOMContainer |
| [pixijs-scene-gif](pixijs-scene-gif/SKILL.md) | Animated GIF sources and playback |
| [pixijs-scene-graphics](pixijs-scene-graphics/SKILL.md) | Vector paths, drawing commands, fills, and strokes |
| [pixijs-scene-mesh](pixijs-scene-mesh/SKILL.md) | Mesh geometry, planes, ropes, and perspective |
| [pixijs-scene-particle-container](pixijs-scene-particle-container/SKILL.md) | Large numbers of lightweight particles |
| [pixijs-scene-sprite](pixijs-scene-sprite/SKILL.md) | Sprites, animation, nine-slice, and tiling |
| [pixijs-scene-text](pixijs-scene-text/SKILL.md) | Canvas text, BitmapText, HTMLText, and styles |
| [pixijs-ticker](pixijs-ticker/SKILL.md) | Animation tick callbacks, delta time, and FPS control |

## Run audio reference fixtures

Keep the repository checkout together. Find the test file in
the reference contract or its validation cases. Run that test
from the repository root with the
[validation interpreter](../README.md#validate). The test supplies
the import paths for the sibling reference modules it uses.
Run this command for the offline-analysis fixture.

```sh
python3 -m unittest discover -s tests -p 'test_audio_offline_analysis.py' -v
```

Run the full repository suite if a focused test is unavailable
or the check crosses skills. Use the engineering contracts when
implementing the method in another language.

Add future procedures here as they become useful. Keep project-specific recipes
explicit about their applicability and verified revision. A skill may suggest a
method; it does not supply permission to execute it or override project instructions.
