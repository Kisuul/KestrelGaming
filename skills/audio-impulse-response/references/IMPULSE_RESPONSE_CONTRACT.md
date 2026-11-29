# Impulse response measurement contract

## Path and support

Name the excitation tap and the response tap. Identify
the channels, signal scale, gain, and units at each tap.
The discrete response units are output units per input
unit. A change of tap or gain changes the result.

Align the taps on a common sample grid using measured
timing or a qualified mapping. Equal sample rates alone
give no evidence of alignment. Keep each original span,
epoch, rate, and any mapping evidence. If a required
interval contains a gap, reacquire it. With a changing
path or overloaded tap, qualify the capture before
using a linear model.
[Sample timing](../../audio-timebase-sync/SKILL.md) ·
[Measurement provenance](../../audio-analysis-provenance/SKILL.md)

Set the start of the realized excitation to $s$. Use
$N_x$ excitation samples. Declare an assumed causal
impulse response of $N_h$ samples, including its delay.
Use the model $y[n]=\sum_i x[n-i]h[i]+e[n]$ on
$[s,s+L)$, with $L=N_x+N_h-1$. Capture every sample in
this interval. Add measured guard frames before and
after it as needed. Inspect the baseline, headroom,
and tail. Repeat with a longer capture if the tail
is still significant. Keep these guard observations
when you crop the analysis interval.

For frequency-domain division, zero-pad the finite
excitation and the complete output interval to the
same length $M\ge L$. Padding adds positions on the
transform grid. A missing observed frame still makes
the capture incomplete. When $M<L$, periodic folding
can bring a late response into the early part of the
recording. [Smith, Acyclic FFT Convolution](https://www.dsprelated.com/freebooks/sasp/Acyclic_FFT_Convolution.html)

## Inverse and excitation

Use an observed single-sample impulse of amplitude
$a\ne0$ for direct extraction. Divide the aligned
response by $a$. Keep its sign and scale.

For a broadband measurement, retain the realized
excitation and response. Use the unnormalized forward
DFT with exponent $-j2\pi kn/M$. State the usable band.
Set a power floor for $P_k=|X[k]|^2$ in the stated DFT
scaling. Require positive, resolved power at or above
the floor. At qualified bins compute

$$
\widehat H[k]=\frac{X[k]^*Y[k]}{P_k+\lambda}.
$$

Use $\lambda=0$ for direct spectral division. If you
regularize, state the value in the same power scale
as $P_k$. For an exact linear recording and a qualified
bin, the estimate is $H[k]P_k/(P_k+\lambda)$. Its gain
therefore depends on the regularization. If you scale
both recordings by $c$, scale the power floor and
$\lambda$ by $c^2$ for the same estimator.

A bin with zero reference power supplies no direct
measurement there. Keep its unavailable status even
when you fill the coefficient with zero for inversion.
A finite-support model can sometimes infer a value
using other observations. State the extra model when
you make that inference.

Use conjugate pairs for the real inverse. Give DC and
even Nyquist one contribution each. Give the other
nonnegative bins two real contributions. Use $1/M$
in the inverse. Retain the full $M$-sample grid, the
mask, and the chosen time interval. Masking and
regularization change the waveform. Inspect ringing
around arrivals and energy outside the retained
response support.

For a swept measurement, keep the matching inverse
and its delay. Verify the usable excitation and
record the output through its tail. Check repeat
captures or a second level when time variation or
nonlinearity can affect the result. A matched
exponential sweep can distinguish harmonic responses
when the chosen sweep and inverse give sufficient
time separation.
[Stimulus design](../../audio-test-signals/SKILL.md) ·
[Farina, 2000, §§2–3](https://angelofarina.it/Public/Papers/134-AES00.PDF) ·
[Müller and Massarani, 2001](https://aes.org/publications/elibrary-page/?id=10189)

## Timing and residual

Choose a search interval within $[0,N_h)$. State a
positive threshold in response units. Use the first
sample whose magnitude meets the threshold. Report
the greatest nonzero magnitude in the interval and
keep its sign. Use the earliest index for a tie in
the reference.

For observed delay $d$, the reported raw index is
$s+d$. If an independent measurement establishes
an acquisition offset $c$, report corrected delay
$d-c$ in samples and $(d-c)/f_s$ in seconds. Keep
the raw index and the correction evidence. Apply the
correction to the reported timing once. The recorded
waveform and residual retain the observed grid.

Convolve the retained $N_h$ taps with the realized
excitation. Subtract the prediction from the capture
over the complete observed model interval. Keep this
residual in response-tap units. A small residual
supports the measured fit on that interval. To
qualify an arrival as a physical event, check its
sensitivity to the chosen band, window, threshold,
and timing reference. Use repeat captures or an
independent timing marker when the claim requires it.

## Offline reference

The reference accepts a pair of complete
`CaptureWindow` objects and a selected channel on
each. They must share the clock domain, epoch label,
sample origin, and exact rate. Each retains its tap,
units, channel order, and span. Use the capture
producer to enforce continuity. Compute any
cross-clock mapping before constructing this common
grid.

Supply the response length, arrival threshold, and
any required guards. The default arrival interval is
the complete response support. With no transform
length, use one observed excitation sample. For
spectral division, supply a length up to 256 and
a power floor in the unnormalized grid. The capture
window type admits up to 1,024 frames of finite
binary64 or signed 32-bit integer samples per channel.
The optional script uses the capture types from
`audio-oscilloscope` and the DFT helpers from
`audio-phase-coherence`.

The reference keeps integer sample positions and
rational arithmetic on the represented samples and
DFT roots. At bins with exact axis roots it tests the
computed power directly. At other bins it also marks
$0<P_k\le(2^{-48}\sum_n|x[n]|)^2$ as unresolved when
the bin satisfies the user floor. This is a guard
against cancellation near the precision of the root
calculation. Set a separate floor from the measured
noise and the required accuracy. The reference
states the result as one of `qualified`, `unexcited`,
`below_floor`, or `unresolved` for each bin.

The result preserves the original captures and the
modeled interval. It returns the nonnegative bins
and valid-bin mask for the spectral method. An
unexcited direct impulse or a grid with no qualified
bins yields an unavailable response. A measured
zero transfer with qualified excitation yields
zero taps. The peak fields describe the returned
estimate under the declared search and threshold.

[Reference calculation](../scripts/reference_impulse_response.py) ·
[Independent fixture values](VALIDATION_CASES.md)
