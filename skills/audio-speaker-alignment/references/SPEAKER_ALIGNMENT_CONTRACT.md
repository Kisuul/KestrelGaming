# Speaker alignment contract

## Measurement plan

Specify the two branches and keep their roles in
the same order at each receiver. Record the
crossover, routing, baseline control settings,
drive level, polarity, geometry, and units. Define
the intended overlap band, required bins and
positions, and target output. Set the delay
budget, step, measurement tolerance, and
acceptable level and headroom before comparing
settings. Use the actual acoustic transfers,
which include the loudspeakers and their filters.

Choose a window suitable for the task. A
direct-path check can use a shorter gate than a
seat measurement of bass response. Allow time
for the low end of the band and the latest
response under trial. Check the effect of the
window when the proposed delay moves significant
energy into its taper or beyond an edge.
[Acoustic crossover examples](https://www.linkwitzlab.com/crossovers.htm)

## Timing and support

At each receiver, excite the two paths in
separate takes. Preserve the reference tap,
receiver tap, clock, sample rate, raw capture
identities, and observed spans. Map the same
reference event to a frame in each take. Express
the half-open analysis window as signed frame
offsets from that anchor. Require observed
measurement samples over the full interval.
Use the same offsets and taper for both paths
at that position. A separate take can have
its own raw epoch and frame indices.

Identify the direct arrival on the reference
clock when arrival matters. Check preceding
response energy if a reflection gives the
largest correlation peak. Preserve the relative
arrivals if the transfer export removes bulk
delay or advances a branch. Retain the phase
correction as a signed frame count. Check the
window and retained response separately from
the phase correction.

Qualify the complex transfers on matching
frequencies. Check excitation, coherence, and
usable path level. Use measured support for
the declared target. Keep the same gain setup,
sample rate, drive reference tap, and units at
all positions. Use calibrated timing and
matching windows within each pair.
[Transfer bin qualification](../../audio-transfer-response/references/TRANSFER_RESPONSE_CONTRACT.md#bin-qualification) ·
[Coherence evidence](../../audio-phase-coherence/references/PHASE_COHERENCE_CONTRACT.md#interpret-the-estimate) ·
[Impulse response timing](../../audio-impulse-response/references/IMPULSE_RESPONSE_CONTRACT.md#timing-and-residual)

## Coherent sum

Use the negative-exponent transform convention.
Let $H_A$ and $H_B$ be complex transfers on the
shared reference, before the new controls. Use
positive linear gain multipliers $a,b$, added
delays $d_A,d_B$ in seconds, and relative polarity
$\sigma$ on B. Keep A at its measured polarity.

$$
S(f) = aH_A(f)e^{-j2\pi f d_A}
      +\sigma bH_B(f)e^{-j2\pi f d_B},\qquad \sigma\in\{+1,-1\}.
$$

If the stored trace was advanced by $c$ seconds,
restore it with $e^{-j2\pi f c}$. For prediction,
use $c+d$ in the exponent on that stored path.
Use a negative $c$ for a trace that was moved
later. Convert frame counts to seconds using
the measured rate. Reduce phase turns modulo
one before evaluating the rotation.

For relative timing correction, add delay to
the earlier path. Inverting polarity adds a
half-turn at every frequency. Added delay
changes phase in proportion to frequency. At
one frequency the two controls can yield
the same magnitude. Test them across the band.
Common added delay rotates the complex sum
and consumes latency. It preserves magnitude
in this model.
[Alignment Tool](https://www.roomeqwizard.com/help/help_en-GB/html/graph_allspl.html) ·
[Delay and phase units](../../audio-group-delay/references/GROUP_DELAY_CONTRACT.md#timing-and-units)

## Setting comparison

Compare one fixed positive gain pair at a time.
Use the same set of required position and
frequency pairs for every candidate. Check the
weaker branch after the fixed gains. A positive
magnitude at or above the declared minimum
passes the level check. A branch zero or failed
quality check leaves that bin unavailable.
Keep missing positions and missing bins visible.

For qualified bins, calculate the fraction of
ideal in-phase power.

$$
Q(f)=\frac{|S(f)|^2}{\left(a|H_A(f)|+b|H_B(f)|\right)^2}.
$$

Keep the complex sum in transfer units and
the power fraction. A complete predicted
cancellation between two qualified paths is
a valid zero. For each position, give its
weakest supported bin. Rank a setting by its
minimum $Q$ only when all required positions
and bins qualify. Prefer the largest minimum.
Keep each setting within the declared score
tolerance of the best. Report both added
delays and their units. Include common delay
when checking the latency budget.

Check the absolute output and gain balance.
A very weak second path can give a high $Q$
with little change in output. Compare other
gain pairs against the level and headroom
requirements on their declared support. Use
a narrower or denser grid when the measured
data justify it. A result covers the required
bins supplied to the comparison.
[Independent values](VALIDATION_CASES.md)

## Combined measurement

Apply the chosen controls within the system
budget. Measure the combined output on the
same receiver, taps, window, and reference.
Record the applied gains, delays, and polarity.
Restore any advance on the observed trace.
Calculate observed minus predicted as a
complex residual at each supported bin.
Keep missing observations and qualified
zeros explicit. Check repeatability,
gain, timing, gating, routing, and nonlinear
behavior if the residual exceeds tolerance.

## Offline reference

The [reference](../scripts/reference_speaker_alignment.py)
compares supplied settings for a two-path
linear response. It uses the pack's sampled
transfer and capture provenance records.
Supply a timing anchor inside the observed
reference span and an observed measurement
span that encloses the window. Pass the
upstream qualification flag with each complex
sample. The reference checks the declared
records and uses the flags to select support.

Supply up to 16 required positions, 1,024
positive frequencies through Nyquist, and
256 distinct settings, with up to 131,072
position, frequency, and setting combinations.
Each added delay must be a nonnegative
multiple of the control step and fit the
declared per-path budget. The comparison
returns available bin predictions even
when the global score is unavailable.

Preserve exact frame arithmetic before
rotation. Use represented trigonometric
coefficients and rational complex sums.
For a very small offset from a quadrant
axis, retain its signed first-order phase
term before scaling by the path magnitude.
Scale the fixed in-phase denominator before
calculating its roots. The reported power
fraction can round to zero even when the
retained complex sum has a nonzero term.
