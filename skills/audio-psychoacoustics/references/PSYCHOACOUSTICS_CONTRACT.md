# Psychoacoustics contract

## Level and model

Declare the signal, channel, listening condition,
and perceptual quantity. Record the presentation
path and the level at the listening position
when the model requires calibrated pressure.

| Quantity | Use and record |
| --- | --- |
| Digital level in dBFS | State the full-scale reference and the RMS or peak convention. |
| Sound pressure level in air | Use calibrated RMS pressure and a reference of $20\,\mu\mathrm{Pa}$. Record the measurement position and support. |
| Loudness level in phon | Use the specified 1 kHz reference and the equal-loudness procedure. ISO 226:2023 applies to pure continuous tones under stated listening conditions. |
| Predicted loudness in sone | Select a named model, input calibration, and presentation. ISO 532-1:2017 gives Zwicker methods for stationary and time-varying sounds. |
| Programme loudness in LKFS | Use the specified programme weighting, channel treatment, and integration or gating rules. |

Use a measured calibration or playback transfer
to obtain pressure from the digital signal.
Record the gain, frequency range, presentation
geometry, and channel. For ISO 226, check the
frontal free-field and binaural conditions, the
listener population, and the contour range.
[ISO 226:2023](https://www.iso.org/standard/83117.html) ·
[ISO 532-1:2017](https://www.iso.org/standard/63077.html) ·
[SPL metering](../../audio-spl-metering/SKILL.md) ·
[Microphone calibration](../../audio-microphone-calibration/SKILL.md) ·
[Programme loudness](../../audio-program-loudness/SKILL.md)

## Auditory bandwidth

Equivalent rectangular bandwidth (ERB) expresses
the area of a filter's power response as a
rectangle with the same peak power gain. For
center frequency $f_c$ in Hz, the nominal fixture
uses the LTFAT approximation

$$
B_{\rm ERB}=24.7+\frac{f_c}{9.265}\quad\mathrm{Hz}.
$$

Use the approximation under a declared auditory
model and listening condition. Declare the filter
shape and gain. For amplitude
response $H(f)$, set $G(f)=|H(f)|^2$.
For positive peak power gain $G_{\rm pk}$ and
represented support $D$, compute

$$
B_D=\frac{\int_D G(f)\,df}{G_{\rm pk}}.
$$

Record the nominal width, gain profile, peak, and
frequency support. Record truncation at DC or
Nyquist. The normalized width from the retained
area describes the represented part of the
filter. Check the full profile when using its
overall width.
[LTFAT auditory bandwidth](https://ltfat.org/doc/auditory/audfiltbw.html) ·
[Glasberg and Moore (1990)](https://doi.org/10.1016/0378-5955%2890%2990170-T)

## Filter power

For one-sided noise power spectral density $S_n$
in power per Hz, use

$$
P_n=\int_D S_n(f)G(f)\,df.
$$

With flat density $S_0$, the power is
$S_0G_{\rm pk}B_D$. With shaped noise, include
the filter gain at each frequency. Use a noise
reference or a declared separation of the target
and noise.

For the piecewise fixture, multiply the density
and power gain by their absolute overlap width
in Hz. Sum the products. Record where either
quantity is unavailable. A declared zero in
either factor gives zero admitted noise on its
interval. Broadband power needs density over
the whole requested band.

Keep the PSD's sidedness and bin-power convention.
For FFT-derived density, preserve the estimator's
power at DC and Nyquist and its folded interior
power. If the model spreads bin power over an
interval, divide that power by the chosen interval
width. State the resolution of the approximation.
[Power spectral density](../../audio-power-spectral-density/SKILL.md) ·
[Coverage fixtures](VALIDATION_CASES.md#frequency-coverage)

## Masking evidence

Use the same unit for target and noise power.
For a known target at $f_t$, multiply its
power by $G(f_t)$ for the filtered comparison.
For each admitted support, compute
$10\log_{10}(P_s/P_n)$ when both powers are
available. Keep the zero-power cases explicit.
Record broadband and filtered comparisons with
their frequency supports.

Masking depends on the masker and target
spectra, levels, and relative timing. Keep
their onsets, offsets, and presentation
conditions when comparing trials. Use a named
masking model validated for these conditions,
or measured listening data, for a threshold.
Use filter power and SNR to diagnose changes
in the admitted energy.
[Noise and SNR](../../audio-noise-snr-sinad/SKILL.md) ·
[Noise placement fixture](VALIDATION_CASES.md#equal-total-noise)

## Offline reference

[Reference](../scripts/reference_psychoacoustics.py) ·
[Regression checks](../../../tests/test_audio_psychoacoustics_reference.py)

Give the reference a sample rate and ordered
one-sided density bands, with at most 1,024
bands. Give it ordered bands of constant
power gain and a declared peak gain. Use
half-open intervals. The gain model can
extend above Nyquist. The requested
comparison band lies between DC and Nyquist.

The result retains the partition of the
requested band, missing frequency intervals,
and both noise powers. It reports the area
of the known gain inside the request and
the declared gain area above Nyquist. Use the
reported gain gaps when interpreting the
represented bandwidth.

The optional tonal target must be inside
the half-open request and use the same power
unit as the noise. Unavailable power and a
ratio of zero to zero have no SNR value.
Positive target power with zero noise has
infinite SNR. Zero target power with positive
noise has negative infinite SNR. The checks
cover the specified signal arithmetic.
