# SPL metering goldens

[Executable checks](../test_audio_spl_metering_reference.py) ·
[Contract](../../skills/audio-spl-metering/references/SPL_METERING_CONTRACT.md)

## Pressure and coverage

Use the airborne reference $1/50000$ Pa. Use Z identity for
the scalar pressure fixtures. Declare one calibrated tap on
a 48 kHz sample clock.

| Probe | Expected evidence |
| --- | --- |
| Acquired pressure has 1 Pa RMS. | 93.979400 dB re 20 µPa. A 1 Pa peak sine gives 90.969100 dB Leq and 93.979400 dB sample peak. |
| The stated calibrator is 94.000 dB and the digital RMS is $1/8$ in input units. | 1.002374467 Pa RMS and 8.018995738 Pa per input unit. Keep that gain and halve the digital RMS to get 87.979400 dB. |
| Combine equal durations at 0.020 and 0.200 Pa RMS. | Pooled power is 0.0202 Pa² and Leq is 77.032914 dB. Use three times as much duration at 0.020 Pa and get 0.0103 Pa² and 74.107772 dB. |
| At $O=2^{60}+52$, acquire two frames at 1 Pa RMS, skip four, then acquire two more in a fresh epoch with unchanged clock and calibration. | The request $[O,O+8)$ has missing support $[O+2,O+6)$. Four frames give observed level 93.979400 dB. Full Leq and interval-wide temporal maxima are unavailable. |
| Acquire four zero frames. In a second query, supply no frames. | The acquired interval has measured zero power and minus infinity dB. The second query has unavailable level. |

## Fast and Slow

| Probe | Expected evidence |
| --- | --- |
| Initialize at zero. Apply 1 Pa² for Fast's 6,000 frames or Slow's 48,000 frames, then zero Pa² for the same duration. | Each state reaches $1-e^{-1}$ Pa² and then $(1-e^{-1})e^{-1}$ Pa². These give 91.987399 and 87.644454 dB. Leq over both spans is 90.969100 dB. |
| At $O$, feed $(0,0,2,0,0,0,0,0)$ Pa. Check one block and several partitions. | The Fast maximum is 0.0006666111142 Pa² at exclusive frontier $O+3$. The Fast end is 0.0006660558363 Pa² at $O+8$. |
| Process a nonzero warm-up block before a silent measured interval. | The measured interval has zero Leq power and a decaying time-weighted state. Start a fresh epoch to clear this history. |
| Process all source positions with an explicit detector reset between adjacent blocks. | Aggregate compatible pressure energy over the full positions. Retain block maxima. The interval-wide time-weighted maximum has no single continuous history. |
| Start both states at zero. At 48 kHz with Z weighting, feed one sample of $2^{-1074}$ Pa. | Fast and Slow round to zero RMS and give minus infinity dB. The exact Leq mean square is $2^{-2148}$ Pa², giving about −6372.145 dB for the measured frame. |

## Frequency weighting

Normalize the experimental bilinear designs at 1 kHz. The
table uses literal frequencies at 48 kHz input rate. The
standard's nominal 16 kHz row uses a preferred center of
approximately 15,848.932 Hz. Compare like frequencies.

| Frequency | A analog | A digital | C analog | C digital |
| ---: | ---: | ---: | ---: | ---: |
| 100 Hz | −19.1428 dB | −19.1469 dB | −0.2996 dB | −0.2995 dB |
| 1 kHz | 0 dB | 0 dB | 0 dB | 0 dB |
| 4 kHz | +0.9633 dB | +0.9256 dB | −0.8260 dB | −0.8658 dB |
| 10 kHz | −2.4918 dB | −3.7079 dB | −4.4055 dB | −5.6236 dB |
| 16 kHz | −6.7063 dB | −13.1405 dB | −8.6346 dB | −15.0703 dB |

On the 257-point 20 Hz to 4 kHz sweep, the largest sampled
analog deviations were 0.03773221 dB for A and 0.03985023 dB
for C. An independent SOS implementation reproduced level
74.832462724 dB for the A-weighted 100 Hz sine at 1 Pa RMS,
and 93.679929913 dB for C. Measure the second half of a
one-second observation to preserve settled filter history.
[Weighting design goals](https://citationregulator.vofoxsolutions.com/iec/111)
