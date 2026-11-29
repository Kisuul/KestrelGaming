# Microphone calibration goldens

[Executable checks](../test_audio_microphone_calibration_reference.py) ·
[Contract](../../skills/audio-microphone-calibration/references/MICROPHONE_CALIBRATION_CONTRACT.md)

## Scale and drift

| Probe | Expected evidence |
| --- | --- |
| At 48 kHz use a 1 kHz reference of 94.100 dB re 20 µPa and 0.05000 RMS tap units. | The pressure is 1.01398141655 Pa RMS and the scale is 20.27962833099 Pa per tap unit. At exactly 94.000 dB the reference is 1.00237446725 Pa. |
| Measure 0.01250 RMS at the same gain. Then double the tap gain and calculate with the old scale. | The first result is 0.25349535414 Pa RMS or 82.05880017344 dB. The stale result is 88.07940008672 dB. The application rejects the changed gain record. |
| After 0.05000 RMS, see 0.04900 RMS on the same reference. | Sensitivity changes by −0.17547848615 dB and $K$ changes by +0.17547848615 dB. The scale ratio is $50/49$. A 0.15 dB limit fails and a 0.20 dB limit passes. |
| Instead, change the effective level from 94.100 dB to 94.000 dB and the RMS from 0.05000 to $0.05\cdot10^{-0.1/20}$. | The raw tap level shifts by −0.1 dB. The stimulus-normalized sensitivity change is zero. |
| At $O=2^{60}+53$, begin the pressure span at $O+960$. Use 960 frames of a 0.01250 RMS 1 kHz tone in four 240-frame blocks. | The pressure epoch starts at $O+960$. All blocks share that origin and retain their absolute positions. The SPL reference measures 82.05880017344 dB with 960 observed frames. |
| Acquire two frames, skip four, and acquire two more. Use the same calibration and a new pressure epoch after the gap. | Only four of the eight requested frames contribute to exposure. The complete-interval Leq is unavailable. |

## Tone measurement

Use 48 kHz. Generate each cosine with amplitude $\sqrt{2}$
times its listed RMS. Use phase in radians and start at sample zero.

| Probe | Expected evidence |
| --- | --- |
| Use 960 frames with 0.05 RMS at 1 kHz and phase 0.37, 0.01 RMS at 3 kHz and phase 0.73, and DC 0.02. | The 1 kHz fit gives 0.05 RMS with 0.01 RMS residual. AC broadband RMS is about 0.05099019514. Raw RMS is about 0.05477225575. Using these as the tone gives scale errors of −0.170333 and −0.791812 dB respectively. |
| Use 989 frames with 0.05 RMS at 997.25 Hz and phase 0.37, and DC 0.02. | A known-frequency fit with an intercept recovers 0.05 RMS. Rectangular bin 21 gives 0.03501686722 RMS with sine scaling. Calibrating from that bin gives a scale error of +3.09385429819 dB. |

## Field response

| Probe | Expected evidence |
| --- | --- |
| In the B&K 4231 half-inch example, use 94.00 dB pressure and 93.85 dB for the assigned free-field reference. | The transfer ratio is 0.98287887300. Applying the same transfer twice incurs a further −0.15 dB error. The correction keeps one ID across its stage and revision records. |
| Measure 20 mV RMS at a point with sensitivity 0.100 V/Pa. Try 0.050 V/Pa as the scalar at that point. | The point value is 0.200 Pa RMS. The stale scalar gives 0.400 Pa RMS. In a separate chain with $S=0.050$ V/Pa and $G=2$ tap units/V, $K=10$ Pa/tap unit. |
| Use 0 dB and $20\log_{10}2$ as forward response points at 1 and 4 kHz. | Correction factors at 1, 2 and 4 kHz are 1, $1/\sqrt{2}$, and $1/2$. Use the same factors with opposite dB signs under the inverse convention. Preserve an explicit anchor offset. |
| Use 0 and 6 dB at $f_0=1000$ Hz and $f_1=f_0(1+2^{-k})$ for $k=1070$ through 1074. Query one-quarter, one-half, and three-quarters of the exact interval. | Forward corrections are −1.5, −3, and −4.5 dB. The same values entered as inverse dB give +1.5, +3, and +4.5 dB. These synthetic gaps check interpolation arithmetic. |

## Uncertainty

| Probe | Expected evidence |
| --- | --- |
| Use standard uncertainties 0.20, 0.10, and 0.15 dB with distinct source IDs. | Standard uncertainty is 0.26925824036 dB. Expanded uncertainty for the stated $k=2$ is 0.53851648071 dB. |
| Use one source with 0.20 and 0.06 dB contributions to the first and second inputs, and an independent 0.08 dB source for the second input. Keep the independent 0.15 dB term. | The first two inputs have correlation 0.60. Equal coefficient signs give 0.31064449134 dB. Opposite signs give 0.22022715546 dB. |
| Use the same 0.20 dB source on both sides of a pre/post difference. Add independent 0.10 dB terms to both sides. | The shared source cancels. The standard uncertainty of the difference is 0.14142135624 dB. |
