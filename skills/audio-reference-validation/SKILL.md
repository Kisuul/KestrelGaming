---
name: audio-reference-validation
description: Validate audio measurement results against independent references. Use for exact fixtures, FFT or PSD normalization checks, timing and support assertions, tolerance design, published test cases, and locating the first divergent result.
---

# Audio reference validation

Use [DSP test fixtures](../audio-dsp-test-fixtures/SKILL.md) for
repeatable sample inputs. Use [numerical stability](../audio-numerical-stability/SKILL.md)
if the first error depends on magnitude or precision.

1. **Define the claim.** Record the
   quantity, units, tap, signal support,
   and analysis profile. State the
   expected output and availability.
   [Claim and evidence](references/REFERENCE_VALIDATION_CONTRACT.md#claim-and-evidence)
2. **Choose independent evidence.**
   Derive a small exact scale anchor.
   Add a direct calculation, a useful
   property, or a published test case
   for the claim under review.
   [Claim and evidence](references/REFERENCE_VALIDATION_CONTRACT.md#claim-and-evidence)
3. **Set acceptance criteria.** Check
   the sample grid, labels, shape,
   units, and support before the
   numeric comparison. Fix tolerances
   before you inspect the result.
   [Comparison](references/REFERENCE_VALIDATION_CONTRACT.md#comparison)
4. **Falsify the check.** Run at least
   one plausible wrong result for
   each important claim. Record the
   first divergence and the scope of
   the executed evidence.
   [Fault isolation](references/REFERENCE_VALIDATION_CONTRACT.md#fault-isolation)

[Validation cases](references/VALIDATION_CASES.md) ·
[Offline comparator](references/REFERENCE_VALIDATION_CONTRACT.md#offline-comparator)
