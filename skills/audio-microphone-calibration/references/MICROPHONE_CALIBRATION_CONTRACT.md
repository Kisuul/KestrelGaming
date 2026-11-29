# Microphone calibration contract

[Path and reference](#path-and-reference) ·
[Tone measurement](#tone-measurement) ·
[Scalar conversion and drift](#scalar-conversion-and-drift) ·
[Response correction](#response-correction) ·
[Uncertainty](#uncertainty) ·
[Reference operation](#reference-operation)

## Path and reference

Identify the microphone, input or interface, channel, tap
units, full-scale convention, gain, pad, filter and gain
control settings. Record the sample rate, clock, and epoch.
Keep the input format and processing revision with the
calibration. A new gain or processing configuration needs
a verified scale for that path.
[PCM scale and valid bits](../../audio-sample-formats/references/PCM_FORMAT_CONTRACT.md) ·
[Sample and epoch provenance](../../audio-analysis-provenance/SKILL.md)

Record the calibrator and certificate, microphone and
adapter, tone frequency, applied level, and environmental
conditions that affect the reference. Identify the physical
coupler reference and any equivalent field level assigned
for the measurement. Keep each correction's sign, source,
and application stage. IEC 60942 gives the calibrator
scope. Use the actual certificate and applicable manual
to determine the reference level.
[IEC 60942](https://webstore.iec.ch/en/publication/30045)

Pressure, free-field, and diffuse-field sensitivities
describe different sound fields. For free-field work,
identify the incidence of the sound. The Type 4231 manual
assigns 93.85 dB in its half-inch free-field example at
the 94 dB pressure setting. Some instrument calibration
routines include this field correction. Record the
effective reference field and the adjustment it includes.
[B&K 4231 manual, §2.2 and Table 2.1](https://www.bksv.com/-/media/literature/Manuals/ba5341.ashx) ·
[NIST field sensitivity](https://www.nist.gov/publications/importance-free-field-calibration-microphones) ·
[IEC pressure comparison scope](https://webstore.iec.ch/en/publication/24988) ·
[IEC free-field reciprocity scope](https://webstore.iec.ch/en/publication/25105)

## Tone measurement

Use a complete, settled capture at fixed gain. Confirm the
coupler fit. Check upstream overload and gain control from
acquisition evidence. Measure the fundamental at the known
calibrator frequency. Use a sine fit with a DC term, or a
band RMS estimator checked for window response, leakage,
and residual energy. Record the sample interval, estimator,
RMS, and qualification decisions. Repeat the acquisition
after reseating when fit repeatability is material.
[RMS convention](../../audio-rms-crest-factor/SKILL.md) ·
[Calibration tone fixtures](../../../tests/fixtures/AUDIO_MICROPHONE_CALIBRATION_GOLDENS.md#tone-measurement)

## Scalar conversion and drift

Use $p_0=20\,\mu\mathrm{Pa}$ for airborne sound pressure.
Let $L_c$ be the effective calibration level and $x_c$ the
qualified fundamental RMS in tap units.

$$
p_c=p_0 10^{L_c/20},\qquad K=p_c/x_c,\qquad p[n]=Kx[n].
$$

$K$ is in pascals per tap unit. Match the RMS conventions.
One pascal RMS is about 93.979400 dB. Exactly 94.000 dB
corresponds to about 1.002374467 Pa RMS. If the microphone
sensitivity is $S$ V/Pa and the downstream conversion is
$G$ tap units/V at the reference frequency, $K=1/(GS)$.
Use a known $G$ to convert from a microphone certificate
to PCM units. A valid volt measurement already gives the
input units for $S$.
[Airborne SPL reference](../../audio-spl-metering/references/SPL_METERING_CONTRACT.md#pressure-calibration)

Apply $K$ on the qualified path and band. A one-tone
calibration establishes the scalar at that frequency.
Extend it to a band when the response evidence supports
the scalar approximation. Preserve the raw sample
positions, channel, source clock, and missing spans.

Compare qualified pre and post checks on the same path,
frequency, and reference conditions. With $r_i=x_i/p_i$,
the sensitivity change is $20\log_{10}(r_{\rm post}/r_{\rm pre})$.
The scale change has the opposite sign. The pressure ratio
accounts for different effective stimulus levels. Retain both
check intervals and the declared drift limit. Determine the
time of a change from separate evidence before correcting
past data.
[Scale and drift fixtures](../../../tests/fixtures/AUDIO_MICROPHONE_CALIBRATION_GOLDENS.md#scale-and-drift)

## Response correction

Keep the source, curve revision, target field and incidence,
frequency support, effective anchor, and sign convention.
At a measured point, let $R(f)$ be the magnitude response
in tap units per Pa in the intended conditions. If
$R_c=1/K$ and the forward curve is
$D(f)=20\log_{10}(|R(f)|/R_c)$, apply
$K(f)=K10^{-D(f)/20}$. If the file already gives the inverse
correction $C(f)$, use $K(f)=K10^{C(f)/20}$. For example,
REW uses a forward gain convention and subtracts the
response in dB. Keep any field offset at the anchor.
[REW calibration file convention](https://www.roomeqwizard.com/help/help_en-GB/html/meter.html)

Query only the overlap of the measured band and curve
support. The reference interpolates dB on log frequency
between exact frequency knots. For a relative spacing
$x \le 2^{-53}$, it uses the exact $x$ for $\ln(1+x)$.
The error is at most $x^2/2$. It retains the spacing
through the weighted dB calculation before rounding the
result. These bounds concern arithmetic on the declared
knots. Physical frequency resolution comes from the
measurement and calibration data.

Use a stable correction ID across revisions of the same
correction. Reject an ID that is already in the tap or
reference correction record.
Magnitude data support point corrections. Waveform
equalization needs independent complex response data and
a verified filter with known delay and support.
[Response fixtures](../../../tests/fixtures/AUDIO_MICROPHONE_CALIBRATION_GOLDENS.md#field-response)

## Uncertainty

Express each standard uncertainty in the output model's
dB domain. Include reference level, fit and repeatability,
path gain, and response terms as they apply. With sensitivity
coefficients $\mathbf c$ and covariance $\Sigma$, use
$u_c^2=\mathbf c^{\mathsf T}\Sigma\mathbf c$. Record the
basis of any coverage factor $k$ and report $U=ku_c$.
Retain unknown contributing terms as unknown.

The reference uses independent error sources. A shared
source has one ID and can contribute to several inputs.
Sum its signed standard contributions before squaring.
Then sum variances across independent source IDs. For
example, correlation 0.60 between inputs with standard
uncertainties 0.20 and 0.10 dB can use one source with
contributions 0.20 and 0.06 dB and a second source with
contribution 0.08 dB to the second input. Use the input
model's signs. A shared calibrator term can cancel in a
before/after difference.
[JCGM 100:2008, §§5–6](https://doi.org/10.59161/jcgm100-2008e) ·
[Uncertainty fixtures](../../../tests/fixtures/AUDIO_MICROPHONE_CALIBRATION_GOLDENS.md#uncertainty)

## Reference operation

Supply a `CalibrationPath`, `CalibratorReference`, and
`ToneObservation` to establish a `Calibration`. The
caller supplies measured RMS and qualification from
the acquisition. Use one calibration per channel.
For broader scalar use, provide the supported band
and its evidence ID. `compare_checks` uses ordered
observations on one verified epoch and comparable
acoustic conditions.

Call `calibrate_window` with a raw `CaptureWindow`, the
qualified signal band and field, and a unique pressure
epoch ID. The output starts its epoch at its first
converted frame by default. For subsequent contiguous
windows, pass the same ID and the first window's origin.
After a gap, use a new pressure epoch at the next observed
frame. Supply the output `CaptureWindow` and calibration
ID to the SPL reference. Split input for its block limit.
[SPL coverage and ingest](../../audio-spl-metering/references/SPL_METERING_CONTRACT.md#reference-operation)

Use `calibrate_magnitude` for a single RMS point. Give
the measurement band and, when used, a `ResponseCurve`
anchored to the active calibration. An unsupported point
or field gives an unavailable result. A measured zero
gives zero Pa on qualified support. For both paths, pass
declared overload evidence and handle numerical range
errors as unavailable pressure. Report in tap units
when an absolute calibration is unavailable.

Use the [offline reference](../scripts/reference_microphone_calibration.py)
with the accepted SPL reference and its dependencies on
the import path. Use the [fixtures](../../../tests/fixtures/AUDIO_MICROPHONE_CALIBRATION_GOLDENS.md)
to verify the method with synthetic data. Use a traceable
reference, actual acquisition conditions, and a measured
uncertainty budget for a physical calibration claim.
