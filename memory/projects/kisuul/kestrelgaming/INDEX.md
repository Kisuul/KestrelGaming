# Kisuul/KestrelGaming

**All 73 planned DSP skills are on the audio development branch.** [Curriculum inventory and pack review](handoffs/2026-11-17-audio-curriculum-status-r01.md)

| Record | Status | Use |
| --- | --- | --- |
| [Project profile](PROFILE.md) | Active | Repository identity, source baseline, and maintenance map |
| [Mathematics curriculum roadmap](2026-11-03-math-curriculum-roadmap.md) | Archived | Historical initialization and future curriculum roadmap; follow the completion handoff for current evidence |
| [Mathematics independent audit](2026-11-03-math-skills-independent-audit.md) | Archived | Historical audit and evidence corrections at the listed revisions |
| [Mathematics adversarial review (2026-11-04)](2026-11-04-math-core-adversarial-audit-v01.md) | Active | Pinned independent audit, bounded helper counterexamples, positive checks and evidence limits |
| [Mathematics documentation hardening work order](handoffs/2026-11-03-math-documentation-hardening-r01.md) | Superseded | Earlier documentation-only plan; replaced by the full package completion handoff |
| [Mathematics package completion](handoffs/2026-11-03-math-package-completion-r02.md) | Archived | Original delivery evidence for the six procedures, fixture repairs and evaluation protocol; see the acceptance decision for current status |
| [Mathematics package final acceptance (2026-11-23)](2026-11-23-math-package-final-acceptance-3bec.md) | Active | Owner's final acceptance for Kestrel Core, re-verification on current main, Windows test-path fix, and what acceptance does not claim |
| [PixiJS v8 skill import handoff](handoffs/2026-11-05-pixijs-skills-import-r01.md) | Active | Prepared integration branch, official upstream provenance, compatibility risks, and scoped acceptance checks |
| [CI Python runner drift (2026-11-19)](2026-11-19-ci-python-runner-drift-k1.md) | Active | Why `main`-based CI broke on `ubuntu-26.04`, how to diagnose runner drift, the 3.12 pin decision (PR #27), and local 3.12 test command |
| [Audio engineering curriculum progress and audit checkpoint (2026-11-05)](handoffs/2026-11-05-audio-curriculum-mainline-checkpoint-r01.md) | Active | PR #2 pinned 19/73 status, no-early-merge gate, 451-test CI provenance, numerical audit findings, PPM limitation, next-agent directions |

Task handoffs belong under handoffs/ with a unique task filename.
Historical GitHub checks cover structure and small mathematical examples, not Kestrel agent behavior or production host activation.

## Audio engineering curriculum

| Record | Status | Use |
| --- | --- |
| [Audio curriculum status](handoffs/2026-11-17-audio-curriculum-status-r01.md) | Active | Complete inventory, review evidence, and whole-pack acceptance |
| [SPL metering skill #52 research](handoffs/2026-11-26-audio-spl-metering-research-r01.md) | Active | Calibrated pressure, Leq energy aggregation, and Fast/Slow time weighting |
| [SPL metering skill #52 implementation and review](handoffs/2026-11-28-audio-spl-metering-implementation-r01.md) | Archived | Accepted in PR #76. Calibrated exposure, measurement coverage, detector ready times, and checked A/C response |
| [Microphone calibration skill #53 research](handoffs/2026-11-26-audio-microphone-calibration-research-r01.md) | Active | Reference level, chain gain, field response and uncertainty |
| [Microphone calibration skill #53 implementation and review](handoffs/2026-11-28-audio-microphone-calibration-implementation-r01.md) | Archived | Accepted in PR #77. Qualified tap calibration, pressure handoff, drift, field response, and signed uncertainty |
| [Impulse response skill #54 research](handoffs/2026-11-26-audio-impulse-response-research-r01.md) | Active | Linear support, deconvolution, spectral nulls and wrapped echoes |
| [Impulse response skill #54 implementation and review](handoffs/2026-11-28-audio-impulse-response-implementation-r01.md) | Archived | Accepted in PR #78. Guarded linear inversion, excitation mask, signed arrivals, and residual checks |
| [Room acoustics skill #55 research](handoffs/2026-11-26-audio-room-acoustics-research-r01.md) | Active | Decay fit ranges, usable tail, noise-floor bias and clarity |
| [Room acoustics skill #55 implementation and review](handoffs/2026-11-28-audio-room-acoustics-implementation-r01.md) | Archived | Accepted in PR #79. Qualified decay fits, exact energy splits, and noise and tail checks |
| [Speaker alignment skill #56 research](handoffs/2026-11-26-audio-speaker-alignment-research-r01.md) | Active | Coherent crossover sums, arrival timing, delay and polarity |
| [Speaker alignment skill #56 implementation and review](handoffs/2026-11-28-audio-speaker-alignment-implementation-r01.md) | Archived | Accepted in PR #80. Fixed-gain comparison, shared timing and support, and combined response residuals |
| [Spatial localization skill #57 research](handoffs/2026-11-26-audio-spatial-localization-research-r01.md) | Active | Signed pair delays, propagation bounds, narrowband and geometry ambiguity |
| [Spatial localization skill #57 implementation and review](handoffs/2026-11-28-audio-spatial-localization-implementation-r01.md) | Archived | Accepted in PR #81. Calibrated lag bounds, complete pair support, and position and bearing ambiguity |
| [Surround analysis skill #58 research](handoffs/2026-11-26-audio-surround-analysis-research-r01.md) | Active | Channel identity, labeled routing probes, headroom and LFE paths |
| [Surround analysis skill #58 implementation and review](handoffs/2026-11-28-audio-surround-analysis-implementation-r01.md) | Archived | Accepted in PR #82. Labeled matrix checks, peak bounds, joint power, and signed output residuals |
| [Loopback latency skill #59 research](handoffs/2026-11-26-audio-loopback-latency-research-r01.md) | Active | Path timing, first and strongest arrivals, exact clocks and drift |
| [Loopback latency skill #59 implementation and review](handoffs/2026-11-29-audio-loopback-latency-implementation-r01.md) | Archived | Accepted in PR #83. Qualified probe peaks, paired support, and exact counter diagnostics |
| [Voice activity skill #60 research](handoffs/2026-11-26-audio-voice-activity-research-r01.md) | Active | Decision support, speech boundaries, hysteresis and readiness |
| [Voice activity skill #60 implementation and review](handoffs/2026-11-29-audio-voice-activity-implementation-r01.md) | Archived | Accepted in PR #84. Confirmed boundaries, evidence readiness, gaps, and duration scoring |
| [Formant analysis skill #61 research](handoffs/2026-11-26-audio-formant-analysis-research-r01.md) | Active | Pole conversion, LPC model support and sparse harmonics |
| [Formant analysis skill #61 implementation and review](handoffs/2026-11-29-audio-formant-analysis-implementation-r01.md) | Archived | Accepted in PR #85. Root verification, fit evidence, and envelope peak checks |
| [Speech intelligibility skill #62 research](handoffs/2026-11-26-audio-speech-intelligibility-research-r01.md) | Active | Listening and recognizer scores, modulation transfer and matched references |
| [Speech intelligibility skill #62 implementation and review](handoffs/2026-11-29-audio-speech-intelligibility-implementation-r01.md) | Archived | Accepted in PR #86. Pooled word errors, aligned envelopes, and single-band modulation checks |
| [Perceptual quality skill #63 research](handoffs/2026-11-26-audio-perceptual-quality-research-r01.md) | Active | Listening methods, error localization and aggregation |
| [Perceptual quality skill #63 implementation and review](handoffs/2026-11-29-audio-perceptual-quality-implementation-r01.md) | Archived | Accepted in PR #87. Error windows, mix residual power, and weighted rating support |
| [Psychoacoustics skill #64 research](handoffs/2026-11-26-audio-psychoacoustics-research-r01.md) | Active | Calibrated level, auditory bandwidth and spectral masking |
| [Psychoacoustics skill #64 implementation and review](handoffs/2026-11-29-audio-psychoacoustics-implementation-r01.md) | Archived | Accepted in PR #88. Auditory bandwidth, spectral coverage, and filtered SNR |
| [Sound classification skill #65 research](handoffs/2026-11-26-audio-sound-classification-research-r01.md) | Active | Annotation support, source partitioning, ranking and threshold scores |
| [Sound classification skill #65 implementation and review](handoffs/2026-11-29-audio-sound-classification-implementation-r01.md) | Archived | Accepted in PR #89. Source and group audits, label coverage, F1, and tied ranking |
| [Source separation skill #66 research](handoffs/2026-11-26-audio-source-separation-research-r01.md) | Active | Stem assignment, gain, reconstruction and SI-SDR |
| [Source separation skill #66 implementation and review](handoffs/2026-11-29-audio-source-separation-implementation-r01.md) | Archived | Accepted in PR #90. Aligned support, whole-unit source identity, SI-SDR, and raw reconstruction |
| [Denoising evaluation skill #67 research](handoffs/2026-11-26-audio-denoising-evaluation-research-r01.md) | Active | Target preservation, noise reduction, listening and scorer evidence |
| [Denoising evaluation skill #67 implementation and review](handoffs/2026-11-29-audio-denoising-evaluation-implementation-r01.md) | Archived | Accepted in PR #91. Paired support, component gains, residual distortion, and quiet-target evidence |
| [Onset detection skill #36 research](handoffs/2026-11-21-audio-onset-detection-research-r01.md) | Active | Positive flux, attack timing, spectral motion, peak readiness, and scoring fixtures |
| [Onset detection skill #36 implementation](handoffs/2026-11-26-audio-onset-detection-implementation-r01.md) | Archived | Accepted in PR #59. Positive novelty, exact peak readiness, callback replay, and event matching |
| [Stereo correlation skill #31 implementation and review](handoffs/2026-11-21-audio-stereo-correlation-implementation-r01.md) | Archived | Accepted in PR #41. Exact window moments, binary64 rounding, and measured mono retention |
| [Multiresolution spectrum skill #24 review handoff](handoffs/2026-11-17-audio-multiresolution-spectrum-implementation-r01.md) | Archived | Accepted in PR #25. Implementation evidence includes 35 focused tests, 627 repository tests, and numerical comparisons. |
| [Audio skill library implementation and backlog — 19/73 checkpoint](handoffs/2026-11-03-audio-skills-roadmap.md) | Superseded | Historical milestone, prior numerical evidence and past assignments; follow the current status above |
| [Beat tracking skill #37 research](handoffs/2026-11-21-audio-beat-tracking-research-r01.md) | Active | Tempo and phase hypotheses, weak-evidence paths, timing, and beat-scoring fixtures |
| [Beat tracking skill #37 implementation](handoffs/2026-11-26-audio-beat-tracking-implementation-r01.md) | Archived | Accepted in PR #60. Period evidence, phase paths, elapsed support, and merged onset replay |
| [Spectral descriptors research](handoffs/2026-11-20-audio-spectral-descriptors-research-r01.md) | Active | Discrete PSD weighting, endpoint mass, gain invariance and flux checks |
| [Harmonic analysis research](handoffs/2026-11-20-audio-harmonic-analysis-research-r01.md) | Active | Peak interpolation, harmonic assignment, resolution and ambiguous fundamentals |
| [Cepstral analysis research](handoffs/2026-11-20-audio-cepstral-analysis-research-r01.md) | Active | Real cepstrum, parity, spectral nulls, echo coefficients and liftering |
| [Oscilloscope waveform capture research](handoffs/2026-11-20-audio-oscilloscope-research-r01.md) | Active | Sample-clocked waveform capture, min/max projection and transient preservation |
| [Scope triggering research](handoffs/2026-11-20-audio-scope-triggering-research-r01.md) | Active | Edge qualification, exact pre/post capture, holdoff and callback boundaries |
| [Vectorscope research](handoffs/2026-11-20-audio-vectorscope-research-r01.md) | Active | Aligned stereo pairs, sum/difference geometry, viewport scaling and sampling artifacts |
| [Stereo correlation skill #31 research](handoffs/2026-11-21-audio-stereo-correlation-research-r01.md) | Active | Zero-lag correlation, level and DC effects, mono fold-down, and portable fixtures |
| [Group delay skill #35 research](handoffs/2026-11-21-audio-group-delay-research-r01.md) | Active | Phase-slope units, timing origin, branch ambiguity, spectral nulls, and aperture checks |
| [Programme loudness skill #20 research and test matrix](handoffs/2026-11-14-audio-program-loudness-research-r01.md) | Active | Historical research baseline at 19/73; BS.1770-5, R128/3341, gates and independent test-case planning |
| [Programme loudness skill #20 review handoff](handoffs/2026-11-16-audio-program-loudness-implementation-r01.md) | Archived | Historical implementation and review evidence; skill now accepted |
| [Loudness Range skill #21 review handoff](handoffs/2026-11-17-audio-loudness-range-implementation-r01.md) | Archived | Historical Tech 3342 gates, official LRA measures and 528-test implementation checkpoint; skill now accepted |
| [Envelope dynamics skill #22 implementation and review handoff](handoffs/2026-11-17-audio-envelope-dynamics-implementation-r01.md) | Archived | Initial 32-test implementation snapshot; subsequent corrected PR #21 passed 564 tests and merged |
| [Fractional-octave RTA skill #23 review handoff](handoffs/2026-11-17-audio-fractional-octave-rta-implementation-r01.md) | Archived | Historical IEC base-10 geometry, Welch integration and reviewed test evidence; PR #23 merged |
| [PPM metering skill #19 primary-source research](handoffs/2026-11-05-audio-ppm-metering-research-r01.md) | Active | Historical research at 18 of 73 accepted. Type IIb profiles, burst tests, and one-pole falsification. |
| [PPM skill #19 implementation — known standard nonconformance](handoffs/2026-11-05-audio-ppm-metering-completion-r01.md) | Active | Fitted historical burst model, 32 tests/451 CI, explicit frequency-flatness failure, 19/73 milestone and next loudness assignment |
| [Audio VU metering skill #18 completion](handoffs/2026-11-05-audio-vu-metering-completion-r01.md) | Active | Verified calibrated VU detector, 42 tests, independent SciPy ballistics and 18/73 milestone |
| [Audio parallel execution plan](handoffs/2026-11-04-audio-parallel-execution-plan-r01.md) | Active | Bounded concurrent development, coordinator-owned ledger and reviewable child branches; 15/73 baseline |
| [Lane A — audio numerical stability research and implementation specification](handoffs/2026-11-04-audio-numerical-stability-lane-a-research-r01.md) | Active | Owner-assigned mathematics-first Lane A; source findings, portable test vectors, review gates and next implementation steps |
| [Lane A audio numerical stability implementation and review](handoffs/2026-11-04-audio-numerical-stability-lane-a-completion-r01.md) | Active | Historical child evidence: 40 focused tests, 377-test CI and expected-red rejection regression; now integrated via reviewed Lane A record |
| [Lane A numerical stability reviewed integration — skill #17](handoffs/2026-11-04-audio-numerical-stability-lane-a-integration-r01.md) | Active | PR #12 merged into audio branch only; 377 post-merge tests, 17/73 developed, 56 pending |
| [Parallel Task 1 — analysis provenance agent brief](handoffs/2026-11-04-audio-analysis-provenance-agent-task-01-r01.md) | Active | Historical initial agent assignment, now fulfilled by PR #11; use reviewed Lane B integration handoff for current state |
| [Audio provenance Agent 01 completion handoff](handoffs/2026-11-04-audio-analysis-provenance-agent01-f6a3c2.md) | Active | Historical 24-test child implementation; later independently corrected and integrated via reviewed Lane B handoff |
| [Audio provenance reviewed integration — skill #16](handoffs/2026-11-04-audio-provenance-integration-r01.md) | Active | PR #11 accepted into audio branch; 3 defects fixed, 337 passing tests, 16/73 milestone |
| [Audio stream-buffering skill #15 completion](handoffs/2026-11-04-audio-stream-buffering-completion-r01.md) | Active | Verified FIFO/xrun module with 36 tests, CI evidence, 15/73 milestone and next numerical-stability assignment |
| [Audio filter-design skill #14 completion](handoffs/2026-11-04-audio-filter-design-completion-r01.md) | Active | Verified FIR/IIR module and SciPy evidence; 14/73, 59 pending; next audio-buffering assignment |
| [Group delay skill #35 implementation and review](handoffs/2026-11-21-audio-group-delay-implementation-r01.md) | Archived | Accepted in PR #48. Filter derivatives, qualified aperture slopes, timing offsets, and spectral support |
| [Audio curriculum checkpoint — 13/73](handoffs/2026-11-04-audio-curriculum-checkpoint-13-of-73-r01.md) | Active | Verified 2026-11-04 branch snapshot, 60 pending modules, owner merge gate and safe next-agent pickup |
| [Audio owner full-completion merge gate](2026-11-04-audio-curriculum-full-completion-gate-r01.md) | Active | Owner decision: no merge of PR #2 until all 73 audio modules are completed |
| [Cross-correlation skill #34 implementation and review](handoffs/2026-11-21-audio-cross-correlation-implementation-r01.md) | Archived | Accepted in PR #47. Clock-referenced delay, paired lag support, exact score ranking, and peak ambiguity |
| [Mid/Side analysis skill #32 implementation and review](handoffs/2026-11-21-audio-mid-side-analysis-implementation-r01.md) | Archived | Accepted in PR #42. Exact component power, RMS rounding, gain and mono delivery, and band cancellation |
| [Phase and coherence skill #33 implementation and review](handoffs/2026-11-21-audio-phase-coherence-implementation-r01.md) | Archived | Accepted in PR #44. Paired Welch support, signed cross phase, exact pooled powers, and diagnostic fixtures |
| [Cross-correlation skill #34 research](handoffs/2026-11-21-audio-cross-correlation-research-r01.md) | Active | Signed lag and sample support, linear FFT checks, peak ambiguity, and PHAT limits |
| [Harmonic analysis skill #26 implementation and review](handoffs/2026-11-20-audio-harmonic-analysis-implementation-r01.md) | Archived | Accepted in PR #32. Peak refinement, controlled resolution fixtures, exact harmonic gates, and review evidence |
| [Audio parallel-agent onboarding](handoffs/2026-11-04-audio-parallel-work-onboarding-r01.md) | Active | Proposed unclaimed work lanes, safe branches, agent handoffs and coordinator checks |
| [Independent audio skills audit](2026-11-03-audio-skills-independent-audit.md) | Active | Review findings, verification gaps, numerical edges, and targeted remediation |
| [PR #2 mathematics integration assignment](handoffs/2026-11-03-audio-math-integration-workorder-r01.md) | Archived | Completed Math core merge, conditional audio reuse, numerical/timing repairs and 153-test/live differential evidence |
| [Skill 20 Gauge gate/provenance corrections](handoffs/2026-11-16-audio-program-loudness-gauge-correction-r02.md) | Active | Exact-input gate decisions, original hostile failures, 502-test checks, verified 53-file EBU replay and pending adversarial acceptance |
| [Spectral descriptors skill #25 implementation and review](handoffs/2026-11-20-audio-spectral-descriptors-implementation-r01.md) | Archived | Accepted in PR #31. Single-profile PSD shape, exact rolloff ties, numerical and timing fixtures, and review evidence |
| [Cepstral analysis skill #27 implementation and review](handoffs/2026-11-20-audio-cepstral-analysis-implementation-r01.md) | Archived | Accepted in PR #33. Raw FFT parity, exact spectral floors, symmetric envelopes, and review evidence |
| [Oscilloscope skill #28 implementation and review](handoffs/2026-11-20-audio-oscilloscope-implementation-r01.md) | Archived | Accepted in PR #34. Complete sample-clock captures, block validation, and exact display bucket ownership |
| [Scope triggering skill #29 implementation and review](handoffs/2026-11-20-audio-scope-triggering-implementation-r01.md) | Archived | Accepted in PR #35. Exact edge interpolation, holdoff and busy boundaries, and complete capture spans |
| [Audio vectorscope skill #30 implementation and review](handoffs/2026-11-20-audio-vectorscope-implementation-r01.md) | Archived | Accepted in PR #36. Aligned stereo axes, numerical headroom, and continuous viewport geometry |
| [Mid/Side analysis skill #32 research](handoffs/2026-11-21-audio-mid-side-analysis-research-r01.md) | Active | Matrix conventions, band power, Side gain, headroom and mono fold-down fixtures |
| [Phase and coherence skill #33 research](handoffs/2026-11-21-audio-phase-coherence-research-r01.md) | Active | Welch averaging, signed cross phase, segment alignment and uncertainty fixtures |
| [Rhythm analysis skill #38 research](handoffs/2026-11-26-audio-rhythm-analysis-research-r01.md) | Active | Beat-relative positions, subdivision ties, swing and tempo harmonics |
| [Rhythm analysis skill #38 implementation](handoffs/2026-11-26-audio-rhythm-analysis-implementation-r01.md) | Archived | Accepted in PR #61. Exact rhythm measurements, signed grid fits, voice continuity, and timing replay |
| [Pitch tracking skill #39 research](handoffs/2026-11-26-audio-pitch-tracking-research-r01.md) | Active | Lag-difference candidates, voicing, missing fundamental and interpolation fixtures |
| [Pitch tracking skill #39 implementation and review](handoffs/2026-11-26-audio-pitch-tracking-implementation-r01.md) | Archived | Accepted in PR #62. Fixed lag support, range-edge fits, voicing, sample clock, and review evidence |
| [Tuning analysis skill #40 research](handoffs/2026-11-26-audio-tuning-analysis-research-r01.md) | Active | Circular offsets, note weighting, clock calibration and harmonic bias |
| [Tuning analysis skill #40 implementation and review](handoffs/2026-11-26-audio-tuning-analysis-implementation-r01.md) | Archived | Accepted in PR #63. Circular estimates, note-event weights, known-note errors, and calibrated pitch replay |
| [Chroma and harmony skill #41 research](handoffs/2026-11-26-audio-chroma-harmony-research-r01.md) | Active | Calibrated pitch-class folding, tuning, spectral support and triad ambiguity |
| [Chroma and harmony skill #41 implementation and review](handoffs/2026-11-26-audio-chroma-harmony-implementation-r01.md) | Archived | Accepted in PR #65. Conserved pitch-class power, anchored tuning, exact triad scores, bass and frame clock evidence |
| [Event segmentation skill #42 research](handoffs/2026-11-26-audio-event-segmentation-research-r01.md) | Active | Two-sided novelty, unavailable support, boundary timing and scoring |
| [Event segmentation skill #42 implementation and review](handoffs/2026-11-26-audio-event-segmentation-implementation-r01.md) | Archived | Accepted in PR #66. Exact mean-change scores, gap handling, local peaks and confirmation clocks |
| [Temporal fusion skill #43 research](handoffs/2026-11-26-audio-temporal-fusion-research-r01.md) | Active | Exact clock alignment, event association, readiness, late data and shared uncertainty |
| [Temporal fusion skill #43 implementation and review](handoffs/2026-11-26-audio-temporal-fusion-implementation-r01.md) | Archived | Accepted in PR #67. Exact event association, coverage, frontier replay and revisions |
| [Audio test signals skill #44 research](handoffs/2026-11-26-audio-test-signals-research-r01.md) | Active | Exact phase, coherent tones, multitone headroom, and logarithmic sweep fixtures |
| [Audio test signals skill #44 implementation and review](handoffs/2026-11-27-audio-test-signals-implementation-r01.md) | Archived | Accepted in PR #68. Exact phase, block renders, multitone headroom, and sweep response tails |
| [THD and THD+N skill #45 research](handoffs/2026-11-26-audio-thd-thdn-research-r01.md) | Active | Harmonic and residual powers, ratio references, and off-bin rejection |
| [THD and THD+N skill #45 implementation and review](handoffs/2026-11-27-audio-thd-thdn-implementation-r01.md) | Archived | Accepted in PR #69. Coherent power accounting, ratio references, and rejection fixtures |
| [Intermodulation skill #46 research](handoffs/2026-11-26-audio-intermodulation-research-r01.md) | Active | Two-tone product amplitudes, carrier references, aliasing and collisions |
| [Intermodulation skill #46 implementation and review](handoffs/2026-11-27-audio-intermodulation-implementation-r01.md) | Archived | Accepted in PR #70. Signed product geometry, collision groups, calibrated powers, and carrier references |
| [Noise, SNR and SINAD skill #47 research](handoffs/2026-11-26-audio-noise-snr-sinad-research-r01.md) | Active | Band and reference definitions, PSD integration, and quantizer limits |
| [Noise, SNR and SINAD skill #47 implementation and review](handoffs/2026-11-27-audio-noise-snr-sinad-implementation-r01.md) | Archived | Accepted in PR #71. Quiet-input power, driven residual membership, and SNR and SINAD verification |
| [Transfer response skill #48 research](handoffs/2026-11-26-audio-transfer-response-research-r01.md) | Active | Paired response estimates, noise location, delay sign and nulls |
| [Transfer response skill #48 implementation and review](handoffs/2026-11-27-audio-transfer-response-implementation-r01.md) | Archived | Accepted in PR #72. Paired H1 and H2, coherence gates, exact nulls, and timing restoration |
| [Clipping detection skill #49 research](handoffs/2026-11-26-audio-clipping-detection-research-r01.md) | Active | Asymmetric rails, contiguous runs, soft saturation and intersample peaks |
| [Clipping detection skill #49 implementation and review](handoffs/2026-11-27-audio-clipping-detection-implementation-r01.md) | Archived | Accepted in PR #73. Signed rails, float references, streaming run timing, and stage evidence |
| [Dropout detection skill #50 research](handoffs/2026-11-26-audio-dropout-detection-research-r01.md) | Active | Source coverage, overlap, concealed audio and suspect quiet intervals |
| [Dropout detection skill #50 implementation and review](handoffs/2026-11-27-audio-dropout-detection-implementation-r01.md) | Archived | Accepted in PR #74. Exact coverage, playout replacement, and quiet-window support |
| [Codec artifacts skill #51 research](handoffs/2026-11-26-audio-codec-artifacts-research-r01.md) | Active | Presentation alignment, codec trim, transient residuals, and controlled comparisons |
| [Codec artifacts skill #51 implementation and review](handoffs/2026-11-28-audio-codec-artifacts-implementation-r01.md) | Archived | Accepted in PR #75. Presentation trim, exact shifted support, transient residuals, and matched band power |
| [Reference validation skill #68 research](handoffs/2026-11-26-audio-reference-validation-research-r01.md) | Active | Independent oracles, FFT parity, tolerance, and zero padding |
| [Reference validation skill #68 implementation and review](handoffs/2026-11-29-audio-reference-validation-implementation-r01.md) | Archived | Accepted in PR #92. Exact checkpoints, independent spectrum anchors, tolerance boundaries, and fault controls |
| [Measurement uncertainty skill #69 research](handoffs/2026-11-26-audio-measurement-uncertainty-research-r01.md) | Active | Budget inputs, common calibration, covariance, and expanded uncertainty |
| [Measurement uncertainty skill #69 implementation and review](handoffs/2026-11-29-audio-measurement-uncertainty-implementation-r01.md) | Archived | Accepted in PR #93. Linear covariance budgets, shared calibration, repeat means, and coverage reporting |
| [Visualization integrity skill #70 research](handoffs/2026-11-26-audio-visualization-integrity-research-r01.md) | Active | Display support, transient extrema, gaps, and density rebinning |
| [Visualization integrity skill #70 implementation and review](handoffs/2026-11-29-audio-visualization-integrity-implementation-r01.md) | Archived | Accepted in PR #94. Waveform support, gap-aware paths, cursor geometry, and linear spectral coverage |
| [Color scale design skill #71 research](handoffs/2026-11-26-audio-color-scale-design-research-r01.md) | Active | Range, palette semantics, availability cues, and contrast |
| [Color scale design skill #71 implementation and review](handoffs/2026-11-29-audio-color-scale-design-implementation-r01.md) | Archived | Accepted in PR #95. Shared ranges, clipping and floor states, phase seams, and sRGB contrast |
| [Real-time integration skill #72 research](handoffs/2026-11-26-audio-realtime-integration-research-r01.md) | Active | Callback deadlines, bounded queues, and analysis coverage |
| [Real-time integration skill #72 implementation and review](handoffs/2026-11-29-audio-realtime-integration-implementation-r01.md) | Archived | Accepted in PR #96. Callback margins, held-slot ownership, drop intervals, and final coverage |
| [Offline analysis skill #73 research](handoffs/2026-11-26-audio-offline-analysis-research-r01.md) | Active | Chunk state, crop support, convolution tails, and reduction |
| [Offline analysis skill #73 implementation and review](handoffs/2026-11-29-audio-offline-analysis-implementation-r01.md) | Archived | Accepted in PR #97. Filter state, exact crops, terminal output, checkpoint replay, and RMS |
