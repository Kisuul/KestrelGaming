# Audio reference validation contract

[Claim and evidence](#claim-and-evidence) ·
[Comparison](#comparison) ·
[Fault isolation](#fault-isolation) ·
[Spectrum case](#spectrum-case) ·
[Published profile](#published-profile) ·
[Offline comparator](#offline-comparator)

## Claim and evidence

Identify the measurement and its intended use. Record the input
values or generator, source and output taps, rate, clock, ordered
channels, exact interval, and observed support. Pin processing
and calibration, including window, detrend, transform length,
and the reference used for any logarithmic scale. Record the
expected value or state, including readiness and invalid-state
rules. Save the observed output, tested revision, backend, and
configuration.
[Analysis provenance](../../audio-analysis-provenance/references/PROVENANCE_CONTRACT.md) ·
[Mathematical fixture policy](../../math-verification/references/FIXTURE_POLICY.md)

| Evidence | Use |
| --- | --- |
| Exact input and small derived result | Anchor scale, shape, sample positions, and boundary states with an expectation that can be checked from the input. |
| Independent calculation | Recompute the same quantity on the same support. Find shared preprocessing, tables, kernels, or formulas that could cause shared faults. |
| Predictable change or invariance | State what must change and what must hold. Use a separate scale anchor when a shared error can pass the property. |
| Library comparison | Match options, units, sample grid, and versions. Use agreement to corroborate the independent evidence. |
| Published profile | Apply the defined cases, configuration, and tolerances from the named edition. Record which requirements the observed results support. |

## Comparison

Check measurement identity and shape before the numbers. Compare
units, channel order, sample ticks, support ranges, and readiness
exactly. For a withheld measurement, compare its state and the
reason. Report an observed zero as a measured value. Keep gaps
visible and label any accepted partial measurement with its own
support.

For a finite scalar or each selected vector component, the
bounded reference uses this inclusive allowance.

$$
|y-r|\le a+b|r|
$$

Here $r$ is the reference, $y$ is the observed value, $a$ is a
nonnegative absolute allowance in the output's units, and
$b$ is a dimensionless nonnegative relative allowance. Choose
both from the profile or numerical error budget before
examining the implementation result. Use the profile's own
comparison rule when it prescribes one. Check output shape
before elementwise comparison. When you choose a norm instead,
record its elements, weighting, units, and acceptance limit.

Check exact sample coordinates in their integer representation,
including ticks above the range of exact binary64 integers.
Where infinity or zero sign is a required state, check the
declared sign. A finite comparison needs finite real results
and finite allowances. Record the observed and expected values,
absolute error, allowance, and affected component when applicable.
[Numerical stability](../../audio-numerical-stability/references/NUMERICAL_CONTRACT.md)

## Fault isolation

Order the checkpoints from the input claim through the
intermediate quantities to the reported result. Check support
and configuration, then the grid, calibrated linear values,
aggregate, and display units where applicable. Record the first
divergent checkpoint. Use it to select a more local replay and
retain later checks for the corrected result.

Run a plausible faulty result through each important
assertion. For example, a gain change can preserve a wrong
calibration constant. A swapped pair of bins can preserve the
integrated power. Assert the absolute scale and the bin
identities as well as the aggregate. Track missing observations
separately from an executed case that correctly reports
unavailability. Document which deliberately wrong cases failed.
[Validation cases](VALIDATION_CASES.md)

## Spectrum case

Use $N$ observed real samples, a rectangular window, a forward
transform with no scaling, and no detrend. Let $M\ge N$ be the
transform length. Use $c_k=1$ at DC and at Nyquist when $M$ is
even. Use $c_k=2$ at each other positive bin, including the top
bin when $M$ is odd.

$$
p_k=\frac{c_k|X[k]|^2}{MN},\qquad
\mathrm{PSD}_k=\frac{p_k}{f_s/M},\qquad
\sum_k p_k=\frac{1}{N}\sum_{n=0}^{N-1} x[n]^2.
$$

Each $p_k$ has squared signal units. Each PSD ordinate has
squared signal units per hertz. Check frequency $k f_s/M$ and
integrate the linear density with spacing $f_s/M$. When you
pad the same rectangular record, the frequency grid and
individual bin powers can change. The integrated power stays
equal to the input mean square. For shaped windows, use the
declared window-energy convention and derive a separate fixture.
[FFT calibration](../../audio-fft-spectrum/references/FFT_CALIBRATION.md) ·
[PSD calibration](../../audio-power-spectral-density/references/PSD_CALIBRATION.md) ·
[SciPy periodogram](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.periodogram.html)

## Published profile

For an EBU Mode loudness-meter case, pin EBU Tech 3341
(November 2023) and the exact waveform from the published
test set. Table 1 case 1 uses a 20 s in-phase stereo tone at
1 kHz and −23.0 dBFS peak per channel. Check momentary,
short-term, and integrated loudness against −23.0 LUFS with
the published 0.1 LU allowance. Preserve the required
sample rate, meter reset, and reading conditions. Record this
as a published expectation until a matching meter run is
available. Report which profile requirements the tests cover.
Use measurements of the calibrated chain for physical calibration claims.
[EBU Tech 3341](https://tech.ebu.ch/docs/tech/tech3341.pdf) ·
[EBU loudness test set](https://tech.ebu.ch/publications/ebu_loudness_test_set)

## Offline comparator

[Reference](../scripts/reference_validation.py) ·
[Validation cases](VALIDATION_CASES.md) ·
[Regression checks](../../../tests/test_audio_reference_validation.py)

Supply an ordered case of up to 256 distinct checkpoints and
the observations keyed by checkpoint name. Each checkpoint
can describe a scalar, a flat tuple of up to 1,024 components,
or an expected unavailable state with a reason. Exact checks
preserve scalar type, order, and float zero sign. Finite
checks use the declared allowance for each component on the
represented values. Use a separate checkpoint for metadata or
a component with different units or a different tolerance.

The result retains the matched prefix and the first mismatch
or unexecuted checkpoint. Record an explicit reason for an
unexecuted observation where available. A supplied unavailable
result can match an expected unavailable state. The checks
cover the named fields. Preserve the acquisition and run
provenance with the case.
