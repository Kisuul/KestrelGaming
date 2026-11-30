# Psychoacoustics validation cases

## Flat density

Use the nominal ERB relation
$24.7+f_c/9.265$ with frequency in Hz.
Give the filter unit peak power gain and
a one-sided flat density of $10^{-8}$ power
units per Hz across its complete width.

| Center (Hz) | ERB (Hz) | Admitted noise power |
| ---: | ---: | ---: |
| 250 | 51.683270 | $5.1683270\times10^{-7}$ |
| 1,000 | 132.633081 | $1.3263308\times10^{-6}$ |
| 4,000 | 456.432326 | $4.5643233\times10^{-6}$ |

The admitted noise at 4 kHz exceeds that
at 250 Hz by $9.460264$ dB. For a rectangular
realization, place each band symmetrically
around its center. Keep the full band
inside the sampled support.

## Equal total noise

Use 8,000 Hz sampling and request
$[0,4000)$ Hz. Give the target at 1,500 Hz
power $0.001$. Use unit gain on
$[1000,2000)$ Hz and zero gain elsewhere.
Put remote noise in $[2500,3500)$ Hz.
The given noise powers are uniform over
their respective 1,000 Hz intervals. Set
density to zero elsewhere.

| Case | Passband noise | Remote noise | Broadband SNR | Ideal-band SNR |
| --- | ---: | ---: | ---: | ---: |
| A | 0.010 | 0.010 | $-13.010300$ dB | $-10$ dB |
| B | 0.0001 | 0.0199 | $-13.010300$ dB | $+10$ dB |

Set the remote interval's power gain to
$1/4$. The represented gain area is 1,250 Hz.
The filtered noise powers are $0.0125$ and
$0.005075$. The filtered SNRs are $-10.969100$
and $-7.054360$ dB.

For a uniform filter gain on both the
target and all admitted noise, apply the
same nonzero factor to both powers. The
filtered SNR equals the original ratio
on that support.

## Frequency coverage

Use $[0,2000)$ Hz with noise density
$10^{-8}$ on $[0,800)$ Hz and
$3\times10^{-8}$ on $[800,2000)$ Hz.
Use unit gain on $[600,1100)$ Hz and
zero gain elsewhere.

| Probe | Expected result |
| --- | --- |
| Use both density intervals. | The gain overlaps of 200 Hz and 300 Hz give filtered power $1.1\times10^{-5}$. |
| Remove density on $[800,900)$ Hz. | The 100 Hz gap is in the passband. Both requested powers are unavailable. |
| Remove density on $[1100,2000)$ Hz instead. | Filtered power is $1.1\times10^{-5}$. Broadband power is unavailable. |
| Remove gain on a subinterval with positive density. | Report the gain gap and withhold filtered power. Keep the represented area of the known gain. |
| Request a unity rectangle on $[3500,4500)$ Hz with Nyquist at 4,000 Hz. Declare zero gain below it. | Declared width 1,000 Hz. The width represented in the request is 500 Hz. Flat density $10^{-8}$ gives filtered power $5\times10^{-6}$. |
| Use a 1,000 Hz rectangle at power gain $1/2$. | Area is 500 Hz. Peak-normalized width is 1,000 Hz. Flat density $10^{-8}$ gives filtered power $5\times10^{-6}$. |

## Level calibration

Use digital RMS 0.1 and a digital reference
of one. The digital level is $-20$ dB.
Use a playback transfer of 0.2 Pa per
amplitude unit at the test frequency.
Expect 0.02 Pa RMS and 60 dB SPL. Double
the transfer. Expect 0.04 Pa RMS and
66.020600 dB SPL with the same input.

These fixtures use mathematical filters and
synthetic levels. Use eligible listening
evidence to assess thresholds or loudness.
