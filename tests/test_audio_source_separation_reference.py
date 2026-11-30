"""Fixtures for stem identity, alignment, gain, and additive reconstruction."""

from dataclasses import replace
from fractions import Fraction as F
from math import inf, log10
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in (
    "audio-source-separation", "audio-codec-artifacts", "audio-dropout-detection",
    "audio-oscilloscope", "audio-phase-coherence", "audio-power-spectral-density",
    "audio-rms-crest-factor", "audio-timebase-sync",
):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_dropout_detection import FrameInterval
from reference_oscilloscope import CaptureWindow, ScopeEpoch
from reference_source_separation import SeparationProfile, StemCapture, evaluate_separation


START = 2**60 + 66
S = (1, -1, 1, -1)
V = (1, 1, -1, -1)
T = (1, -1, -1, 1)
ZERO = (0,) * 4
DC = (1,) * 4
NAMED = SeparationProfile("named", None)
ANONYMOUS = SeparationProfile("anonymous", None)
ADDITIVE = SeparationProfile("named", 0)


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def scale(values, gain):
    return tuple(gain * value for value in values)


def capture(values, *, start=START, tap="mixture", planes=None, **layout):
    epoch = ScopeEpoch("fixture", 0, F(48_000), "paired clock", tap, "PCM amplitude", ("FC",))
    return CaptureWindow(replace(epoch, **layout), start, (values,) if planes is None else planes)


def stem(source_id, values, *, offset=0, **kwargs):
    return StemCapture(source_id, capture(values, tap=source_id, **kwargs), offset)


def interval(first, last):
    return FrameInterval(START + first, START + last)


class ProjectionFixtures(unittest.TestCase):
    def test_equal_si_sdr_keeps_gain_and_raw_error(self):
        mix = capture(add(S, V))
        refs = (stem("A", S),)
        for gain, interference, projected, residual, mse in (
            (0.5, 0.125, F(1), F(1, 16), F(17, 64)),
            (1, 0.25, F(4), F(1, 4), F(1, 16)),
        ):
            with self.subTest(gain=gain):
                output = add(scale(S, gain), scale(V, interference))
                score, = evaluate_separation(mix, refs, (stem("A", output),), NAMED).whole.scores
                baseline = score.mixture_baseline
                self.assertEqual((baseline.signed_gain, baseline.projected_energy, baseline.residual_energy,
                                  baseline.si_sdr_db, baseline.raw_mse), (1, 4, 4, 0, 1))
                result = score.estimate
                self.assertEqual((result.status, result.signed_gain, result.projected_energy,
                                  result.residual_energy, result.raw_mse), ("finite", gain, projected, residual, mse))
                self.assertAlmostEqual(result.si_sdr_db, 12.041199826559248, places=12)
                self.assertAlmostEqual(score.improvement_db, 12.041199826559248, places=12)

    def test_nonfinite_scores_and_observed_zero_remain_distinct(self):
        ref = stem("A", S)
        for output, status, db, gain, raw_mse in (
            (scale(S, -1), "positive_infinity", inf, -1, 4),
            (V, "negative_infinity", -inf, 0, 2),
            (ZERO, "zero_estimate", None, 0, 1),
        ):
            with self.subTest(status=status):
                report = evaluate_separation(capture(S), (ref,), (stem("A", output),), NAMED)
                score, = report.whole.scores
                self.assertEqual((score.estimate.status, score.estimate.si_sdr_db, score.estimate.signed_gain,
                                  score.estimate.raw_mse), (status, db, gain, raw_mse))
                self.assertIsNone(score.improvement_db)
        zero = evaluate_separation(capture(S), (ref,), (stem("A", ZERO),), NAMED).whole
        self.assertEqual(zero.estimates[0].status, "observed_zero")
        self.assertEqual((zero.scores[0].estimate.projected_energy, zero.scores[0].estimate.residual_energy), (0, 0))

    def test_finite_estimate_with_infinite_baseline_has_no_improvement(self):
        score, = evaluate_separation(
            capture(S), (stem("A", S),), (stem("A", add(S, V)),), NAMED,
        ).whole.scores
        self.assertEqual(score.estimate.si_sdr_db, 0)
        self.assertEqual(score.mixture_baseline.si_sdr_db, inf)
        self.assertIsNone(score.improvement_db)

    def test_inactive_leakage_and_dc_only_reference_are_distinct(self):
        for target, status, leakage in ((ZERO, "observed_zero", 1), (DC, "dc_only", None)):
            with self.subTest(status=status):
                whole = evaluate_separation(
                    capture(V), (stem("A", target),), (stem("A", V),), replace(NAMED, remove_mean=True),
                ).whole
                result = whole.scores[0].estimate
                self.assertEqual(whole.references[0].status, status)
                self.assertEqual((result.status, result.signed_gain, result.inactive_leakage_mse),
                                 ("zero_reference", None, leakage))
                self.assertEqual(result.raw_mse, 1 if target == ZERO else 2)

    def test_dc_policy_keeps_raw_error(self):
        mix = capture(add(S, V))
        ref, est = stem("A", S), stem("A", add(S, DC))
        for remove_mean, db in ((False, 0), (True, inf)):
            with self.subTest(remove_mean=remove_mean):
                whole = evaluate_separation(mix, (ref,), (est,), replace(NAMED, remove_mean=remove_mean)).whole
                self.assertEqual(whole.scores[0].estimate.si_sdr_db, db)
                self.assertEqual(whole.scores[0].estimate.raw_mse, 1)
                self.assertEqual(whole.estimates[0].raw_energy, 8)
                self.assertEqual(whole.estimates[0].effective_energy, 4 if remove_mean else 8)

    def test_stereo_uses_independent_channel_means_and_one_joint_gain(self):
        channels = ("FL", "FR")
        mix = capture(S, planes=(S, S), channel_ids=channels)
        refs = (stem("A", S, planes=(S, S), channel_ids=channels),)
        output = stem("A", S, planes=(add(S, DC), add(scale(S, -1), scale(DC, -2))), channel_ids=channels)
        whole = evaluate_separation(mix, refs, (output,), replace(NAMED, remove_mean=True)).whole
        result = whole.scores[0].estimate
        self.assertEqual((result.signed_gain, result.projected_energy, result.residual_energy, result.si_sdr_db),
                         (0, 0, 8, -inf))
        self.assertEqual(whole.estimates[0].effective_energy, 8)
        self.assertEqual(result.raw_mse, F(9, 2))

    def test_extreme_finite_ratios_keep_their_score_status(self):
        high = 1e308
        low = float.fromhex("0x0.0000000000001p-1022")
        for target, error in ((high, low), (low, high)):
            with self.subTest(target=target):
                whole = evaluate_separation(
                    capture((target, 0)), (stem("A", (target, 0)),),
                    (stem("A", (target, error)),), NAMED,
                ).whole
                result = whole.scores[0].estimate
                self.assertEqual(result.status, "finite")
                self.assertAlmostEqual(result.si_sdr_db, 20 * (log10(target) - log10(error)), places=9)


class AssignmentFixtures(unittest.TestCase):
    def test_perfect_sum_does_not_hide_mid_record_identity_switch(self):
        mix = capture(add(S, V) * 2)
        refs = (stem("A", S + S), stem("B", V + V))
        ests = (stem("u", S + V), stem("w", V + S))
        profile = SeparationProfile("anonymous", 0)
        windows = (interval(0, 4), interval(4, 8))
        report = evaluate_separation(mix, refs, ests, profile, diagnostic_windows=windows)
        self.assertEqual(report, evaluate_separation(mix, refs[::-1], ests[::-1], profile, diagnostic_windows=windows))
        self.assertEqual(report.assignment, (("A", "u"), ("B", "w")))
        self.assertTrue(report.assignment_ambiguous)
        self.assertEqual(report.assignment_score, F(1, 2))
        self.assertEqual(report.whole.reconstruction.reference_mse, 0)
        self.assertEqual(report.whole.reconstruction.estimate_mse, 0)
        for score in report.whole.scores:
            result = score.estimate
            self.assertEqual((result.signed_gain, result.projected_energy, result.residual_energy), (F(1, 2), 2, 6))
            self.assertAlmostEqual(result.si_sdr_db, -4.771212547196625, places=12)
        self.assertEqual(tuple(tuple(score.estimate.si_sdr_db for score in w.scores) for w in report.diagnostics),
                         ((inf, inf), (-inf, -inf)))

    def test_clean_swap_and_extra_are_reported(self):
        mix = capture(add(S, V))
        refs = (stem("A", S), stem("B", V))
        outputs = (stem("u", V), stem("w", S), stem("extra", add(S, V)))
        report = evaluate_separation(mix, refs, outputs, ANONYMOUS)
        self.assertFalse(report.assignment_ambiguous)
        self.assertEqual(report.assignment_score, 2)
        self.assertEqual(report.assignment, (("A", "w"), ("B", "u")))
        self.assertEqual(report.unpaired_estimates, ("extra",))
        named = evaluate_separation(mix, refs, (stem("A", V), stem("B", S)), NAMED)
        self.assertEqual(named.assignment, (("A", "A"), ("B", "B")))
        self.assertIsNone(named.assignment_score)
        self.assertEqual(tuple(score.estimate.si_sdr_db for score in named.whole.scores), (-inf, -inf))

    def test_assignment_maximizes_total_projection_fraction(self):
        mix = capture(add(S, V))
        refs = (stem("A", S), stem("B", V))
        outputs = (stem("u", add(scale(S, 3), scale(V, 2))), stem("w", add(S, T)))
        report = evaluate_separation(mix, refs, outputs, ANONYMOUS)
        self.assertEqual(report.assignment, (("A", "w"), ("B", "u")))
        self.assertEqual(report.assignment_score, F(1, 2) + F(4, 13))
        self.assertFalse(report.assignment_ambiguous)

    def test_rectangular_sets_preserve_unpaired_references(self):
        refs = (stem("A", S), stem("B", V), stem("C", T))
        outputs = (stem("u", V), stem("w", T))
        report = evaluate_separation(capture(add(add(S, V), T)), refs, outputs, ANONYMOUS)
        self.assertEqual(report.assignment, (("B", "u"), ("C", "w")))
        self.assertEqual(report.unpaired_references, ("A",))
        self.assertIsNone(report.whole.scores[0].estimate)
        self.assertIsNotNone(report.whole.scores[0].mixture_baseline)

    def test_anonymous_eligibility_preserves_evidence_for_every_stream(self):
        refs = (stem("A", S), stem("B", ZERO), stem("C", DC))
        outputs = (stem("partial", S, start=START + 1), stem("orthogonal", V),
                   stem("dc", DC), stem("zero", ZERO))
        report = evaluate_separation(capture(S), refs, outputs, replace(ANONYMOUS, remove_mean=True))
        self.assertEqual(report.assignment, (("A", "orthogonal"),))
        self.assertEqual(report.assignment_score, 0)
        self.assertEqual(report.unpaired_references, ("B", "C"))
        self.assertEqual(report.unpaired_estimates, ("dc", "partial", "zero"))
        self.assertEqual(tuple(est.status for est in report.whole.estimates),
                         ("dc_only", "active", "incomplete_support", "observed_zero"))
        self.assertEqual(report.whole.scores[0].estimate.si_sdr_db, -inf)

    def test_fixed_mapping_survives_window_inactivity(self):
        refs = (stem("A", S + ZERO),)
        outputs = (stem("u", S + V),)
        report = evaluate_separation(capture(S + ZERO), refs, outputs, ANONYMOUS, diagnostic_windows=(interval(4, 8),))
        score, = report.diagnostics[0].scores
        self.assertEqual((score.reference_id, score.estimate_id), ("A", "u"))
        self.assertEqual(score.estimate.status, "zero_reference")
        self.assertEqual(score.estimate.inactive_leakage_mse, 1)


class SupportAndClosureFixtures(unittest.TestCase):
    def test_exact_signed_maps_and_overlapping_support(self):
        impulse = (0, 1, 0, 0)
        mix = capture(impulse)
        refs = (stem("A", impulse),)
        for lag in (-3, 3):
            with self.subTest(lag=lag):
                output = stem("A", impulse, start=START + lag, offset=lag)
                exact = evaluate_separation(mix, refs, (output,), NAMED).whole
                self.assertEqual(exact.estimates[0].observed_support, interval(0, 4))
                self.assertEqual(exact.scores[0].estimate.si_sdr_db, inf)
                shifted = evaluate_separation(mix, refs, (replace(output, offset_samples=lag - 1),), NAMED).whole
                self.assertEqual(shifted.estimates[0].observed_support, interval(1, 4))
                self.assertEqual(shifted.scores[0].estimate.status, "incomplete_support")
                self.assertIsNone(shifted.scores[0].estimate.si_sdr_db)
                self.assertEqual(shifted.scores[0].mixture_baseline.si_sdr_db, inf)
        late = evaluate_separation(mix, refs, (stem("A", (0, 0, 1, 0)),), NAMED).whole
        self.assertEqual(late.scores[0].estimate.si_sdr_db, -inf)
        disjoint = evaluate_separation(mix, refs, (stem("A", impulse, start=START + 4),), NAMED).whole
        self.assertIsNone(disjoint.estimates[0].observed_support)

    def test_reference_and_estimate_maps_share_the_mixture_baseline_support(self):
        mix = capture(add(S, V))
        refs = (stem("A", (0,) + S + (0,), start=START + 2, offset=3),)
        outputs = (stem("A", S, start=START - 3, offset=-3),)
        score, = evaluate_separation(mix, refs, outputs, NAMED).whole.scores
        self.assertEqual(score.estimate.si_sdr_db, inf)
        self.assertEqual(score.mixture_baseline.si_sdr_db, 0)
        self.assertIsNone(score.improvement_db)

    def test_raw_closure_includes_extra_and_omitted_outputs(self):
        mix = capture(add(S, V))
        refs = (stem("A", S), stem("B", V))
        for outputs, mse, missing, extra in (
            (refs, 0, (), ()),
            (refs + (stem("extra", add(S, scale(V, -1))),), 2, (), ("extra",)),
            (refs[:1], 1, ("B",), ()),
            ((), 2, ("A", "B"), ()),
        ):
            with self.subTest(estimate_count=len(outputs)):
                report = evaluate_separation(mix, refs, outputs, ADDITIVE)
                self.assertEqual(report.whole.reconstruction.reference_status, "qualified")
                self.assertEqual(report.whole.reconstruction.reference_mse, 0)
                self.assertEqual(report.whole.reconstruction.estimate_mse, mse)
                self.assertEqual((report.unpaired_references, report.unpaired_estimates), (missing, extra))
                for score in report.whole.scores:
                    if score.reference_id in missing:
                        self.assertIsNone(score.estimate)

    def test_bad_reference_sum_withholds_scores_before_dc_removal(self):
        mix = capture(add(add(S, V), DC))
        refs = (stem("A", S), stem("B", V))
        profile = SeparationProfile("anonymous", 0, remove_mean=True)
        report = evaluate_separation(mix, refs, refs, profile, diagnostic_windows=(interval(0, 4),))
        self.assertEqual(report.whole.reconstruction.reference_status, "mismatch")
        self.assertEqual(report.whole.reconstruction.reference_mse, 1)
        self.assertEqual(report.whole.reconstruction.estimate_mse, 1)
        self.assertEqual((report.assignment, report.whole.scores, report.diagnostics[0].scores), ((), (), ()))
        at_limit = evaluate_separation(mix, refs, refs, replace(profile, reference_sum_tolerance=1))
        self.assertEqual(at_limit.whole.reconstruction.reference_status, "qualified")
        self.assertEqual(at_limit.assignment, (("A", "A"), ("B", "B")))

    def test_missing_support_is_not_a_zero_fill(self):
        mix = capture(add(S, V))
        refs = (stem("A", S), stem("B", V))
        partial = stem("B", V[1:], start=START + 1)
        report = evaluate_separation(
            mix, refs, (refs[0], partial), ADDITIVE, diagnostic_windows=(interval(1, 4),),
        )
        self.assertEqual(report.whole.reconstruction.reference_status, "qualified")
        self.assertIsNone(report.whole.reconstruction.estimate_mse)
        results = report.whole.scores
        self.assertEqual((results[0].estimate.si_sdr_db, results[1].estimate.status), (inf, "incomplete_support"))
        self.assertEqual(report.diagnostics[0].scores[1].estimate.si_sdr_db, inf)
        short_ref = evaluate_separation(mix, (refs[0], partial), refs, ADDITIVE)
        self.assertEqual(short_ref.whole.reconstruction.reference_status, "incomplete_support")
        self.assertIsNone(short_ref.whole.reconstruction.reference_mse)
        self.assertEqual(short_ref.whole.reconstruction.estimate_mse, 0)
        self.assertEqual(short_ref.whole.scores, ())

    def test_reject_incompatible_layout_even_with_identical_samples(self):
        mix = capture(S, planes=(S, V), channel_ids=("FL", "FR"))
        refs = (stem("A", S, planes=(S, V), channel_ids=("FL", "FR")),)
        for changed in ({"channel_ids": ("FR", "FL")}, {"rate_hz": F(44_100)},
                        {"clock_domain": "another clock"}, {"units": "volts"}):
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError, "ordered channels"):
                epoch = replace(refs[0].capture.epoch, **changed)
                output = replace(refs[0], capture=replace(refs[0].capture, epoch=epoch))
                evaluate_separation(mix, refs, (output,), NAMED)

    def test_reject_ambiguous_ids_and_invalid_profile_or_alignment(self):
        mix, ref = capture(S), stem("A", S)
        with self.assertRaisesRegex(ValueError, "unique"):
            evaluate_separation(mix, (ref, ref), (), NAMED)
        with self.assertRaisesRegex(ValueError, "reference stem"):
            evaluate_separation(mix, (), (ref,), NAMED)
        with self.assertRaisesRegex(ValueError, "offset"):
            replace(ref, offset_samples=True)
        with self.assertRaisesRegex(ValueError, "diagnostic"):
            evaluate_separation(mix, (ref,), (ref,), NAMED, diagnostic_windows=(interval(0, 5),))
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            replace(NAMED, reference_sum_tolerance=-1)
        with self.assertRaisesRegex(ValueError, "finite"):
            replace(NAMED, reference_sum_tolerance=inf)
