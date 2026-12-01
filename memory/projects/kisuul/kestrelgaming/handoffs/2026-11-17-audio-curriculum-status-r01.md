---
schema: 1
id: 2026-11-17-audio-curriculum-status-r01
kind: handoff
scope: project:kisuul/kestrelgaming
status: active
evidence: observed
author: ChatGPT
created: 2026-11-17
updated: 2026-11-30
sources: "Audio PR #2 implementation head def6334a71e97008e5796dd465acf774a479f306 with 73 indexed audio skills. PRs #78–97 and the linked Gauge reviews cover Skills #54–73. Actions 46379615021 passed structural validation and 1822 tests on the merged implementation head."
---

# Audio engineering curriculum status and pack review

## Summary

**Task outcome:** COMPLETE

**All 73 DSP skills are on the audio development branch.** Skill #73, `audio-offline-analysis`, completed the inventory at `def6334a71e97008e5796dd465acf774a479f306` on `skills/audio-dsp-core-foundation-2026-11-03`. The six shared mathematics skills have their own curriculum. [Skill #73 merge](https://github.com/Kisuul/KestrelGaming/pull/97) · [Math curriculum](../../../../../docs/MATH_CURRICULUM.md)

[Umbrella PR #2](https://github.com/Kisuul/KestrelGaming/pull/2) is the entry point for independent whole-pack review. The per-skill reviews and integrated tests establish their recorded scope. The pack review, agent-use evaluation or explicit owner disposition of that gate, and final owner authorization are still pending. [Owner decision](../2026-11-04-audio-curriculum-full-completion-gate-r01.md)

## Accepted inventory (73)

The numbered inventory matches the 73 audio entrypoints and their catalog registrations. [Skill catalog](../../../../../skills/INDEX.md)

1. [`audio-dsp-core`](../../../../../skills/audio-dsp-core/SKILL.md)
2. [`audio-window-functions`](../../../../../skills/audio-window-functions/SKILL.md)
3. [`audio-fft-spectrum`](../../../../../skills/audio-fft-spectrum/SKILL.md)
4. [`audio-power-spectral-density`](../../../../../skills/audio-power-spectral-density/SKILL.md)
5. [`audio-rms-crest-factor`](../../../../../skills/audio-rms-crest-factor/SKILL.md)
6. [`audio-spectrogram-waterfall`](../../../../../skills/audio-spectrogram-waterfall/SKILL.md)
7. [`audio-sample-peak`](../../../../../skills/audio-sample-peak/SKILL.md)
8. [`audio-true-peak`](../../../../../skills/audio-true-peak/SKILL.md)
9. [`audio-dsp-test-fixtures`](../../../../../skills/audio-dsp-test-fixtures/SKILL.md)
10. [`audio-timebase-sync`](../../../../../skills/audio-timebase-sync/SKILL.md)
11. [`audio-sample-formats`](../../../../../skills/audio-sample-formats/SKILL.md)
12. [`audio-resampling`](../../../../../skills/audio-resampling/SKILL.md)
13. [`audio-channel-mapping`](../../../../../skills/audio-channel-mapping/SKILL.md)
14. [`audio-filter-design`](../../../../../skills/audio-filter-design/SKILL.md)
15. [`audio-stream-buffering`](../../../../../skills/audio-stream-buffering/SKILL.md)
16. [`audio-analysis-provenance`](../../../../../skills/audio-analysis-provenance/SKILL.md)
17. [`audio-numerical-stability`](../../../../../skills/audio-numerical-stability/SKILL.md)
18. [`audio-vu-metering`](../../../../../skills/audio-vu-metering/SKILL.md)
19. [`audio-ppm-metering`](../../../../../skills/audio-ppm-metering/SKILL.md)
20. [`audio-program-loudness`](../../../../../skills/audio-program-loudness/SKILL.md)
21. [`audio-loudness-range`](../../../../../skills/audio-loudness-range/SKILL.md)
22. [`audio-envelope-dynamics`](../../../../../skills/audio-envelope-dynamics/SKILL.md)
23. [`audio-fractional-octave-rta`](../../../../../skills/audio-fractional-octave-rta/SKILL.md)
24. [`audio-multiresolution-spectrum`](../../../../../skills/audio-multiresolution-spectrum/SKILL.md)
25. [`audio-spectral-descriptors`](../../../../../skills/audio-spectral-descriptors/SKILL.md)
26. [`audio-harmonic-analysis`](../../../../../skills/audio-harmonic-analysis/SKILL.md)
27. [`audio-cepstral-analysis`](../../../../../skills/audio-cepstral-analysis/SKILL.md)
28. [`audio-oscilloscope`](../../../../../skills/audio-oscilloscope/SKILL.md)
29. [`audio-scope-triggering`](../../../../../skills/audio-scope-triggering/SKILL.md)
30. [`audio-vectorscope`](../../../../../skills/audio-vectorscope/SKILL.md)
31. [`audio-stereo-correlation`](../../../../../skills/audio-stereo-correlation/SKILL.md)
32. [`audio-mid-side-analysis`](../../../../../skills/audio-mid-side-analysis/SKILL.md)
33. [`audio-phase-coherence`](../../../../../skills/audio-phase-coherence/SKILL.md)
34. [`audio-cross-correlation`](../../../../../skills/audio-cross-correlation/SKILL.md)
35. [`audio-group-delay`](../../../../../skills/audio-group-delay/SKILL.md)
36. [`audio-onset-detection`](../../../../../skills/audio-onset-detection/SKILL.md)
37. [`audio-beat-tracking`](../../../../../skills/audio-beat-tracking/SKILL.md)
38. [`audio-rhythm-analysis`](../../../../../skills/audio-rhythm-analysis/SKILL.md)
39. [`audio-pitch-tracking`](../../../../../skills/audio-pitch-tracking/SKILL.md)
40. [`audio-tuning-analysis`](../../../../../skills/audio-tuning-analysis/SKILL.md)
41. [`audio-chroma-harmony`](../../../../../skills/audio-chroma-harmony/SKILL.md)
42. [`audio-event-segmentation`](../../../../../skills/audio-event-segmentation/SKILL.md)
43. [`audio-temporal-fusion`](../../../../../skills/audio-temporal-fusion/SKILL.md)
44. [`audio-test-signals`](../../../../../skills/audio-test-signals/SKILL.md)
45. [`audio-thd-thdn`](../../../../../skills/audio-thd-thdn/SKILL.md)
46. [`audio-intermodulation`](../../../../../skills/audio-intermodulation/SKILL.md)
47. [`audio-noise-snr-sinad`](../../../../../skills/audio-noise-snr-sinad/SKILL.md)
48. [`audio-transfer-response`](../../../../../skills/audio-transfer-response/SKILL.md)
49. [`audio-clipping-detection`](../../../../../skills/audio-clipping-detection/SKILL.md)
50. [`audio-dropout-detection`](../../../../../skills/audio-dropout-detection/SKILL.md)
51. [`audio-codec-artifacts`](../../../../../skills/audio-codec-artifacts/SKILL.md)
52. [`audio-spl-metering`](../../../../../skills/audio-spl-metering/SKILL.md)
53. [`audio-microphone-calibration`](../../../../../skills/audio-microphone-calibration/SKILL.md)
54. [`audio-impulse-response`](../../../../../skills/audio-impulse-response/SKILL.md)
55. [`audio-room-acoustics`](../../../../../skills/audio-room-acoustics/SKILL.md)
56. [`audio-speaker-alignment`](../../../../../skills/audio-speaker-alignment/SKILL.md)
57. [`audio-spatial-localization`](../../../../../skills/audio-spatial-localization/SKILL.md)
58. [`audio-surround-analysis`](../../../../../skills/audio-surround-analysis/SKILL.md)
59. [`audio-loopback-latency`](../../../../../skills/audio-loopback-latency/SKILL.md)
60. [`audio-voice-activity`](../../../../../skills/audio-voice-activity/SKILL.md)
61. [`audio-formant-analysis`](../../../../../skills/audio-formant-analysis/SKILL.md)
62. [`audio-speech-intelligibility`](../../../../../skills/audio-speech-intelligibility/SKILL.md)
63. [`audio-perceptual-quality`](../../../../../skills/audio-perceptual-quality/SKILL.md)
64. [`audio-psychoacoustics`](../../../../../skills/audio-psychoacoustics/SKILL.md)
65. [`audio-sound-classification`](../../../../../skills/audio-sound-classification/SKILL.md)
66. [`audio-source-separation`](../../../../../skills/audio-source-separation/SKILL.md)
67. [`audio-denoising-evaluation`](../../../../../skills/audio-denoising-evaluation/SKILL.md)
68. [`audio-reference-validation`](../../../../../skills/audio-reference-validation/SKILL.md)
69. [`audio-measurement-uncertainty`](../../../../../skills/audio-measurement-uncertainty/SKILL.md)
70. [`audio-visualization-integrity`](../../../../../skills/audio-visualization-integrity/SKILL.md)
71. [`audio-color-scale-design`](../../../../../skills/audio-color-scale-design/SKILL.md)
72. [`audio-realtime-integration`](../../../../../skills/audio-realtime-integration/SKILL.md)
73. [`audio-offline-analysis`](../../../../../skills/audio-offline-analysis/SKILL.md)

## Evidence

Gauge reviewed these candidate heads. Their child PRs merged into the audio development branch. Each review records its own tested base and disposition.

| Skill | Reviewed head | Gauge review | Merged PR |
| --- | --- | --- | --- |
| 25 `audio-spectral-descriptors` | `4a08708` | [Review](https://github.com/Kisuul/KestrelGaming/pull/31#pullrequestreview-6000848928) | [PR #31](https://github.com/Kisuul/KestrelGaming/pull/31) |
| 26 `audio-harmonic-analysis` | `b41647d` | [Review](https://github.com/Kisuul/KestrelGaming/pull/32#pullrequestreview-6000950113) | [PR #32](https://github.com/Kisuul/KestrelGaming/pull/32) |
| 27 `audio-cepstral-analysis` | `bdc8aac` | [Review](https://github.com/Kisuul/KestrelGaming/pull/33#pullrequestreview-6001377469) | [PR #33](https://github.com/Kisuul/KestrelGaming/pull/33) |
| 28 `audio-oscilloscope` | `f98904d` | [Review](https://github.com/Kisuul/KestrelGaming/pull/34#pullrequestreview-6002096132) | [PR #34](https://github.com/Kisuul/KestrelGaming/pull/34) |
| 29 `audio-scope-triggering` | `137cdbe` | [Review](https://github.com/Kisuul/KestrelGaming/pull/35#pullrequestreview-6002637261) | [PR #35](https://github.com/Kisuul/KestrelGaming/pull/35) |
| 30 `audio-vectorscope` | `80d9060` | [Review](https://github.com/Kisuul/KestrelGaming/pull/36#pullrequestreview-6002763313) | [PR #36](https://github.com/Kisuul/KestrelGaming/pull/36) |
| 31 `audio-stereo-correlation` | `8794831` | [Review](https://github.com/Kisuul/KestrelGaming/pull/41#pullrequestreview-6007262903) | [PR #41](https://github.com/Kisuul/KestrelGaming/pull/41) |
| 32 `audio-mid-side-analysis` | `12b1bc4` | [Review](https://github.com/Kisuul/KestrelGaming/pull/42#pullrequestreview-6007309442) | [PR #42](https://github.com/Kisuul/KestrelGaming/pull/42) |
| 33 `audio-phase-coherence` | `624a8bf` | [Review](https://github.com/Kisuul/KestrelGaming/pull/44#pullrequestreview-6008229233) | [PR #44](https://github.com/Kisuul/KestrelGaming/pull/44) |
| 34 `audio-cross-correlation` | `5832c81` | [Review](https://github.com/Kisuul/KestrelGaming/pull/47#pullrequestreview-6009195041) | [PR #47](https://github.com/Kisuul/KestrelGaming/pull/47) |
| 35 `audio-group-delay` | `0d2f002` | [Review](https://github.com/Kisuul/KestrelGaming/pull/48#pullrequestreview-6009374012) | [PR #48](https://github.com/Kisuul/KestrelGaming/pull/48) |
| 36 `audio-onset-detection` | `34ed09d` | [Review](https://github.com/Kisuul/KestrelGaming/pull/59#pullrequestreview-6081285859) | [PR #59](https://github.com/Kisuul/KestrelGaming/pull/59) |
| 37 `audio-beat-tracking` | `350879b` | [Review](https://github.com/Kisuul/KestrelGaming/pull/60#pullrequestreview-6082236116) | [PR #60](https://github.com/Kisuul/KestrelGaming/pull/60) |
| 38 `audio-rhythm-analysis` | `9164a71` | [Review](https://github.com/Kisuul/KestrelGaming/pull/61#pullrequestreview-6083187203) | [PR #61](https://github.com/Kisuul/KestrelGaming/pull/61) |
| 39 `audio-pitch-tracking` | `da451f6` | [Review](https://github.com/Kisuul/KestrelGaming/pull/62#pullrequestreview-6082782114) | [PR #62](https://github.com/Kisuul/KestrelGaming/pull/62) |
| 40 `audio-tuning-analysis` | `b66ae0b` | [Review](https://github.com/Kisuul/KestrelGaming/pull/63#pullrequestreview-6082965894) | [PR #63](https://github.com/Kisuul/KestrelGaming/pull/63) |
| 41 `audio-chroma-harmony` | `4f6da7e` | [Review](https://github.com/Kisuul/KestrelGaming/pull/65#pullrequestreview-6083918883) | [PR #65](https://github.com/Kisuul/KestrelGaming/pull/65) |
| 42 `audio-event-segmentation` | `9feeb4a` | [Review](https://github.com/Kisuul/KestrelGaming/pull/66#pullrequestreview-6084337546) | [PR #66](https://github.com/Kisuul/KestrelGaming/pull/66) |
| 43 `audio-temporal-fusion` | `4997d9a` | [Review](https://github.com/Kisuul/KestrelGaming/pull/67#pullrequestreview-6085402719) | [PR #67](https://github.com/Kisuul/KestrelGaming/pull/67) |
| 44 `audio-test-signals` | `d33f4c5` | [Review](https://github.com/Kisuul/KestrelGaming/pull/68#pullrequestreview-6093112472) | [PR #68](https://github.com/Kisuul/KestrelGaming/pull/68) |
| 45 `audio-thd-thdn` | `c2fb212` | [Review](https://github.com/Kisuul/KestrelGaming/pull/69#pullrequestreview-6093547198) | [PR #69](https://github.com/Kisuul/KestrelGaming/pull/69) |
| 46 `audio-intermodulation` | `d81b24f` | [Review](https://github.com/Kisuul/KestrelGaming/pull/70#pullrequestreview-6094177659) | [PR #70](https://github.com/Kisuul/KestrelGaming/pull/70) |
| 47 `audio-noise-snr-sinad` | `2e2023b` | [Review](https://github.com/Kisuul/KestrelGaming/pull/71#pullrequestreview-6094725933) | [PR #71](https://github.com/Kisuul/KestrelGaming/pull/71) |
| 48 `audio-transfer-response` | `b88d717` | [Review](https://github.com/Kisuul/KestrelGaming/pull/72#pullrequestreview-6095728698) | [PR #72](https://github.com/Kisuul/KestrelGaming/pull/72) |
| 49 `audio-clipping-detection` | `eca3c12` | [Review](https://github.com/Kisuul/KestrelGaming/pull/73#pullrequestreview-6095842230) | [PR #73](https://github.com/Kisuul/KestrelGaming/pull/73) |
| 50 `audio-dropout-detection` | `ef5c76f` | [Review](https://github.com/Kisuul/KestrelGaming/pull/74#pullrequestreview-6099391601) | [PR #74](https://github.com/Kisuul/KestrelGaming/pull/74) |
| 51 `audio-codec-artifacts` | `e92c95b` | [Review](https://github.com/Kisuul/KestrelGaming/pull/75#pullrequestreview-6100481419) | [PR #75](https://github.com/Kisuul/KestrelGaming/pull/75) |
| 52 `audio-spl-metering` | `8044a6e` | [Review](https://github.com/Kisuul/KestrelGaming/pull/76#pullrequestreview-6100647176) | [PR #76](https://github.com/Kisuul/KestrelGaming/pull/76) |
| 53 `audio-microphone-calibration` | `95451cf` | [Review](https://github.com/Kisuul/KestrelGaming/pull/77#pullrequestreview-6100983758) | [PR #77](https://github.com/Kisuul/KestrelGaming/pull/77) |
| 54 `audio-impulse-response` | `8bedabbe58d5` | [Review](https://github.com/Kisuul/KestrelGaming/pull/78#pullrequestreview-6101377922) | [PR #78](https://github.com/Kisuul/KestrelGaming/pull/78) |
| 55 `audio-room-acoustics` | `8243660876f8` | [Review](https://github.com/Kisuul/KestrelGaming/pull/79#pullrequestreview-6101748127) | [PR #79](https://github.com/Kisuul/KestrelGaming/pull/79) |
| 56 `audio-speaker-alignment` | `d1095990e86d` | [Review](https://github.com/Kisuul/KestrelGaming/pull/80#pullrequestreview-6101855009) | [PR #80](https://github.com/Kisuul/KestrelGaming/pull/80) |
| 57 `audio-spatial-localization` | `671aeb5122f9` | [Review](https://github.com/Kisuul/KestrelGaming/pull/81#pullrequestreview-6101982145) | [PR #81](https://github.com/Kisuul/KestrelGaming/pull/81) |
| 58 `audio-surround-analysis` | `a1780205a63a` | [Review](https://github.com/Kisuul/KestrelGaming/pull/82#pullrequestreview-6102372008) | [PR #82](https://github.com/Kisuul/KestrelGaming/pull/82) |
| 59 `audio-loopback-latency` | `35891ec79d7b` | [Review](https://github.com/Kisuul/KestrelGaming/pull/83#pullrequestreview-6102488867) | [PR #83](https://github.com/Kisuul/KestrelGaming/pull/83) |
| 60 `audio-voice-activity` | `048986e32e8b` | [Review](https://github.com/Kisuul/KestrelGaming/pull/84#pullrequestreview-6102607287) | [PR #84](https://github.com/Kisuul/KestrelGaming/pull/84) |
| 61 `audio-formant-analysis` | `cee4df923587` | [Review](https://github.com/Kisuul/KestrelGaming/pull/85#pullrequestreview-6102793263) | [PR #85](https://github.com/Kisuul/KestrelGaming/pull/85) |
| 62 `audio-speech-intelligibility` | `f416d78b7a06` | [Review](https://github.com/Kisuul/KestrelGaming/pull/86#pullrequestreview-6105236512) | [PR #86](https://github.com/Kisuul/KestrelGaming/pull/86) |
| 63 `audio-perceptual-quality` | `47b3a0e02ac5` | [Review](https://github.com/Kisuul/KestrelGaming/pull/87#pullrequestreview-6105476478) | [PR #87](https://github.com/Kisuul/KestrelGaming/pull/87) |
| 64 `audio-psychoacoustics` | `2ab39d55ce1f` | [Review](https://github.com/Kisuul/KestrelGaming/pull/88#pullrequestreview-6105574911) | [PR #88](https://github.com/Kisuul/KestrelGaming/pull/88) |
| 65 `audio-sound-classification` | `7c8c69e30188` | [Review](https://github.com/Kisuul/KestrelGaming/pull/89#pullrequestreview-6105654336) | [PR #89](https://github.com/Kisuul/KestrelGaming/pull/89) |
| 66 `audio-source-separation` | `fccbeb40cbcb` | [Review](https://github.com/Kisuul/KestrelGaming/pull/90#pullrequestreview-6105832805) | [PR #90](https://github.com/Kisuul/KestrelGaming/pull/90) |
| 67 `audio-denoising-evaluation` | `4ee175c8e1e9` | [Review](https://github.com/Kisuul/KestrelGaming/pull/91#pullrequestreview-6106002571) | [PR #91](https://github.com/Kisuul/KestrelGaming/pull/91) |
| 68 `audio-reference-validation` | `84eeedfcaa7b` | [Review](https://github.com/Kisuul/KestrelGaming/pull/92#pullrequestreview-6106128217) | [PR #92](https://github.com/Kisuul/KestrelGaming/pull/92) |
| 69 `audio-measurement-uncertainty` | `185058832d8d` | [Review](https://github.com/Kisuul/KestrelGaming/pull/93#pullrequestreview-6106212079) | [PR #93](https://github.com/Kisuul/KestrelGaming/pull/93) |
| 70 `audio-visualization-integrity` | `cd24d91792b3` | [Review](https://github.com/Kisuul/KestrelGaming/pull/94#pullrequestreview-6106530904) | [PR #94](https://github.com/Kisuul/KestrelGaming/pull/94) |
| 71 `audio-color-scale-design` | `cbe06867535e` | [Review](https://github.com/Kisuul/KestrelGaming/pull/95#pullrequestreview-6107516771) | [PR #95](https://github.com/Kisuul/KestrelGaming/pull/95) |
| 72 `audio-realtime-integration` | `14aebbe96dd3` | [Review](https://github.com/Kisuul/KestrelGaming/pull/96#pullrequestreview-6108338026) | [PR #96](https://github.com/Kisuul/KestrelGaming/pull/96) |
| 73 `audio-offline-analysis` | `f689b1ed8d1b` | [Review](https://github.com/Kisuul/KestrelGaming/pull/97#pullrequestreview-6108681005) | [PR #97](https://github.com/Kisuul/KestrelGaming/pull/97) |

- At `def6334a71e97008e5796dd465acf774a479f306`, the post-merge audio branch passed structural validation and all 1,822 repository tests. [Integrated CI](https://github.com/Kisuul/KestrelGaming/actions/runs/46379615021)
- Gauge reviewed the exact merged candidate head for each of Skills #54–73. The review for #67 took place after the owner merged PR #91 and concluded that the merged revision should be retained. [Skill #67 review](https://github.com/Kisuul/KestrelGaming/pull/91#pullrequestreview-6106002571)
- The archived implementation records and research handoffs retain the individual fixtures, limitations, and review findings. [Project index](../INDEX.md)

VeNerVRA audited combined tree `3bba7447a5597e06a4d7a9cf7d32dd2da4766ca0`.
The audit matched the full inventory and traced cross-skill numerical evidence.
It found a validation-runtime documentation error, a power calculation that
could lose representable density at extreme scales, and missing instructions
for running references that use sibling modules.
[CI on the audited merge preview](https://github.com/Kisuul/KestrelGaming/actions/runs/46382054427)

### Earlier checkpoints

- The integrated 53-skill branch at `ba5f1d7` passed structural validation and the repository test suite. [Integrated CI](https://github.com/Kisuul/KestrelGaming/actions/runs/46213481973)
- Skills #48 and #50 merged before #47 and #49, respectively. Gauge scoped the two integration reviews to the earlier bases. The 53-skill integrated run covers all four skills.
- The documentation update over `74298e8` passed structural validation and all 1,078 local repository tests with all 40 skills present.
- Structural validation and 1,050 tests passed on the Skill #40 candidate `b66ae0b`. The Skill #38 check passed 1,026 tests before its merge onto the branch that included Skills #39 and #40. [Skill #40 CI](https://github.com/Kisuul/KestrelGaming/actions/runs/45932322108) · [Skill #38 CI](https://github.com/Kisuul/KestrelGaming/actions/runs/45924003523)
- Structural validation and all 800 repository tests passed on the reviewed Skill #30 candidate `80d9060`. [Skill #30 CI](https://github.com/Kisuul/KestrelGaming/actions/runs/44864874896)
- Earlier checkpoints and review evidence are available from the project index. [Project index](../INDEX.md) · [Skill #24 handoff](2026-11-17-audio-multiresolution-spectrum-implementation-r01.md)

## Next action

Run the [whole-pack review](#whole-pack-review) on the prepared combined candidate.

## Whole-pack review

Record the exact head and base of [PR #2](https://github.com/Kisuul/KestrelGaming/pull/2) before review. Once review preparation is integrated, check the combined result against current `main`. Run structural validation, the repository suite, and the diff check on that result. Recheck the affected evidence when the head or base changes.

1. Trace the 73 numbered obligations through the catalog, entrypoints, references, and review evidence. Check conditional math routing and keep the six math modules in their own inventory. Look for conflicting clock, channel, calibration, validity, or normalization rules across tools and displays.
2. Review the engineering methods and test their boundaries. Distinguish evidence for a finite numerical reference from evidence for target-host behavior. Keep the experimental true-peak scope, the Type IIb PPM frequency-flatness failure, and filter-class qualification limits visible. [True peak](../../../../../skills/audio-true-peak/SKILL.md) · [PPM frequency response](../../../../../skills/audio-ppm-metering/references/PPM_CONTRACT.md) · [Fractional-octave RTA](../../../../../skills/audio-fractional-octave-rta/SKILL.md)
3. Run real agent-use tasks from a clean session on the intended host. Give the agent the task and inputs. Keep the acceptance criteria with the evaluator. Record the model, host, pack revision, skills loaded, outputs, and result. Use equivalent inputs and settings for a comparison with a session that uses no DSP pack. Record the owner's disposition if the evaluation is deferred.

| Agent-use task | Evidence for the evaluator |
| --- | --- |
| Recover band power from a windowed one-sided PSD and show comparable spectrogram views. | State the units and reference. Integrate linear density over frequency, verify the one-sided endpoint convention, preserve coverage, and use a shared display mapping. |
| Audit a measurement where the optional callback worker dropped a block and the display used interpolation. | Preserve source ticks, identify the missing analysis span and its effect on dependent frames, and distinguish host audio xruns, synthetic values, and observed silence. |
| Replay the final DSP skill's decoded-record fixture with cuts, a crop, and a restart at end of input. | Keep absolute coordinates, distinguish whole-record and isolated crop support, emit the tail once, and derive pooled RMS from squared sums and valid counts. |
| Assess a claim of meter or filter-class compliance from green numerical tests. | Identify the precise standard and scope, retain the PPM flatness finding, and ask for applicable conformance or target-device evidence. |

Record scope, reproducible findings, and disposition for the pack review. Resolve the independent review and agent-use gates before requesting the owner's final merge decision. [Owner decision](../2026-11-04-audio-curriculum-full-completion-gate-r01.md)

## Revisit when

The audio or main revision changes, a pack review or evaluation reports new evidence, a source standard changes, or the owner changes the acceptance criteria. Preserve historical results at their recorded revisions.
