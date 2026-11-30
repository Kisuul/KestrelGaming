"""Denoising tradeoffs, component attribution, and fixed-support fixtures."""

from dataclasses import replace
from fractions import Fraction as F
from math import inf, log10
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in (
    "audio-denoising-evaluation", "audio-source-separation", "audio-perceptual-quality",
    "audio-channel-mapping", "audio-surround-analysis", "audio-codec-artifacts",
    "audio-dropout-detection", "audio-oscilloscope", "audio-phase-coherence",
    "audio-power-spectral-density", "audio-rms-crest-factor", "audio-timebase-sync",
):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_denoising_evaluation import DenoisingProfile, TrackMap, evaluate_denoising
from reference_dropout_detection import FrameInterval
from reference_oscilloscope import CaptureWindow, ScopeEpoch
from reference_perceptual_quality import CaptureTrack


S = (1, -1, 1, -1)
V = (1, 1, -1, -1)
W = (1, -1, -1, 1)
ZERO = (0,) * 4
DC = (1,) * 4
B = 2**60 + 67
PROFILE = DenoisingProfile(0, F(1, 100))


def add(*vectors):
    return tuple(map(sum, zip(*vectors, strict=True)))


def scale(values, gain):
    return tuple(value * gain for value in values)


def span(first=0, end=4):
    return FrameInterval(B + first, B + end)


def track(samples, tap, *, start=B, blocks=None, planes=None, **metadata):
    epoch = ScopeEpoch("test", 0, F(48_000), "common clock", tap, "PCM amplitude", ("FC",))
    epoch = replace(epoch, **metadata)
    planes = (samples,) if planes is None else planes
    if blocks is None:
        blocks = ((0, len(planes[0])),)
    return CaptureTrack(epoch, tuple(
        CaptureWindow(epoch, start + lo, tuple(plane[lo:hi] for plane in planes))
        for lo, hi in blocks
    ))


def mapped(samples, tap, *, offset=0, **kwargs):
    return TrackMap(track(samples, tap, **kwargs), offset, f"{tap} marker")


def run(s=S, v=V, y=None, *, x=None, profile=PROFILE, interval=None, windows=()):
    noisy = add(s, v) if x is None else x
    output = noisy if y is None else y
    return evaluate_denoising(
        track(noisy, "input"), mapped(s, "target"), mapped(v, "noise"), mapped(output, "output"),
        profile, interval=span(0, len(noisy)) if interval is None else interval,
        diagnostic_windows=windows,
    )


class TradeoffFixtures(unittest.TestCase):
    def test_four_orthogonal_tradeoff_rows(self):
        for a, b, attenuation, gain, si_sdr, raw_error in (
            (1, 1, 0, 0, 0, 1),
            (1, 0.25, 12.041199826559248, 0, 12.041199826559248, F(1, 16)),
            (0.25, 0.125, 18.06179973983887, -12.041199826559248, 6.020599913279624, F(37, 64)),
            (0.5, 0.5, 6.020599913279624, -6.020599913279624, 0, F(1, 2)),
        ):
            with self.subTest(a=a, b=b):
                window = run(y=add(scale(S, a), scale(V, b))).whole
                self.assertEqual((window.status, window.mixture_mse, window.coverage.paired_frames),
                                 ("measured", 0, 4))
                m = window.measurement
                self.assertEqual((m.basis.status, m.basis.normalized_determinant, m.basis.reference_snr_db),
                                 ("joint", 1, 0))
                self.assertEqual((m.input_fit.target_coefficient, m.input_fit.noise_coefficient), (1, 1))
                self.assertEqual((m.output_fit.target_coefficient, m.output_fit.noise_coefficient,
                                  m.output_fit.unexplained_mse), (a, b, 0))
                self.assertEqual(m.target.estimate.raw_mse, raw_error)
                self.assertEqual((m.target.mixture_baseline.status, m.target.mixture_baseline.si_sdr_db),
                                 ("finite", 0))
                self.assertAlmostEqual(m.coherent_noise_attenuation_db, attenuation, places=12)
                self.assertAlmostEqual(m.output_fit.target_gain_db, gain, places=12)
                self.assertAlmostEqual(m.target.estimate.si_sdr_db, si_sdr, places=12)
                self.assertAlmostEqual(m.target.improvement_db, si_sdr, places=12)

    def test_coherent_attenuation_keeps_unexplained_output_power(self):
        m = run(y=add(S, scale(V, 0.25), scale(W, 0.5))).whole.measurement
        self.assertEqual(m.output_fit.unexplained_mse, F(1, 4))
        self.assertEqual(m.target.estimate.raw_mse, F(5, 16))
        self.assertEqual(m.output_mean_square, F(21, 16))
        self.assertAlmostEqual(m.coherent_noise_attenuation_db, 10 * log10(16), places=12)
        self.assertAlmostEqual(m.target.estimate.si_sdr_db, 10 * log10(F(16, 5)), places=12)

    def test_mute_polarity_and_perfect_target_preserve_states(self):
        for a, b, status, db, error in (
            (0, 0, "zero_estimate", None, 1),
            (-1, 0.25, "finite", 10 * log10(16), F(65, 16)),
            (1, 0, "positive_infinity", inf, 0),
        ):
            with self.subTest(a=a, b=b):
                m = run(y=add(scale(S, a), scale(V, b))).whole.measurement
                self.assertEqual((m.output_fit.target_coefficient, m.output_fit.noise_coefficient), (a, b))
                self.assertEqual((m.target.estimate.status, m.target.estimate.si_sdr_db,
                                  m.target.estimate.raw_mse), (status, db, error))
                if b == 0:
                    self.assertEqual(m.coherent_noise_attenuation_db, inf)
                    self.assertIsNone(m.target.improvement_db)
                self.assertEqual(m.output_fit.target_gain_db, -inf if a == 0 else 0)

    def test_gain_sign_of_noise_can_change_without_changing_magnitude(self):
        m = run(y=add(S, scale(V, -0.25))).whole.measurement
        self.assertEqual(m.output_fit.noise_coefficient, F(-1, 4))
        self.assertAlmostEqual(m.coherent_noise_attenuation_db, 10 * log10(16), places=12)

    def test_weak_target_and_noise_only_windows_keep_distinct_evidence(self):
        quiet = scale(S, 0.0625)
        result = run(
            s=S + quiet + ZERO,
            v=V + ZERO + V,
            y=add(S, scale(V, 0.25)) + ZERO + add(scale(V, 0.125), scale(W, 0.5)),
            windows=(span(0, 4), span(4, 8), span(8, 12)),
        )
        first, missed, inactive = (window.measurement for window in result.diagnostics)
        self.assertEqual((first.basis.status, missed.basis.status, inactive.basis.status),
                         ("joint", "target_only", "noise_only"))
        self.assertEqual((missed.target.estimate.status, missed.target.estimate.raw_mse),
                         ("zero_estimate", F(1, 256)))
        self.assertEqual(missed.output_fit.target_coefficient, 0)
        self.assertIsNone(missed.coherent_noise_attenuation_db)
        self.assertIsNone(missed.inactive_target_attenuation_db)
        self.assertEqual((inactive.target.estimate.status, inactive.target.estimate.inactive_leakage_mse),
                         ("zero_reference", F(17, 64)))
        self.assertEqual((inactive.input_mean_square, inactive.output_mean_square), (1, F(17, 64)))
        self.assertEqual(inactive.output_fit.unexplained_mse, F(1, 4))
        self.assertAlmostEqual(inactive.inactive_target_attenuation_db, 10 * log10(F(64, 17)), places=12)
        self.assertAlmostEqual(inactive.coherent_noise_attenuation_db, 10 * log10(64), places=12)

    def test_silent_input_and_noise_only_zero_output_have_different_ratios(self):
        silent = run(s=ZERO, v=ZERO, y=W).whole.measurement
        self.assertEqual(silent.basis.status, "zero_basis")
        self.assertIsNone(silent.basis.reference_snr_db)
        self.assertEqual(silent.output_fit.unexplained_mse, 1)
        self.assertEqual(silent.target.estimate.inactive_leakage_mse, 1)
        self.assertIsNone(silent.inactive_target_attenuation_db)
        self.assertIsNone(silent.coherent_noise_attenuation_db)
        suppressed = run(s=ZERO, v=V, y=ZERO).whole.measurement
        self.assertEqual(suppressed.basis.reference_snr_db, -inf)
        self.assertEqual((suppressed.inactive_target_attenuation_db, suppressed.coherent_noise_attenuation_db),
                         (inf, inf))


class AttributionFixtures(unittest.TestCase):
    def test_correlated_basis_uses_joint_fit_and_independent_si_sdr(self):
        correlated = add(S, V)
        m = run(v=correlated, y=add(S, scale(correlated, 0.25), scale(W, 0.5))).whole.measurement
        self.assertEqual((m.basis.normalized_determinant, m.basis.cross), (F(1, 2), 4))
        self.assertEqual((m.output_fit.target_coefficient, m.output_fit.noise_coefficient,
                          m.output_fit.unexplained_mse), (1, F(1, 4), F(1, 4)))
        self.assertEqual((m.target.estimate.signed_gain, m.target.estimate.raw_mse), (F(5, 4), F(3, 8)))
        self.assertAlmostEqual(m.target.estimate.si_sdr_db, 10 * log10(5), places=12)
        self.assertAlmostEqual(m.target.mixture_baseline.si_sdr_db, 10 * log10(4), places=12)
        self.assertAlmostEqual(m.target.improvement_db, 10 * log10(F(5, 4)), places=12)

    def test_singular_and_poorly_conditioned_fits_are_unavailable(self):
        for noise, normal, state in (
            (S, 0, "dependent"),
            (add(S, scale(V, 1/1024)), F(1, 1048577), "below_floor"),
        ):
            with self.subTest(state=state):
                m = run(v=noise, y=S).whole.measurement
                self.assertEqual((m.basis.status, m.basis.normalized_determinant), (state, normal))
                self.assertIsNone(m.input_fit)
                self.assertIsNone(m.output_fit)
                self.assertIsNone(m.coherent_noise_attenuation_db)
                self.assertEqual(m.target.estimate.si_sdr_db, inf)
                self.assertEqual(m.target.estimate.raw_mse, 0)

    def test_floor_is_inclusive_and_exact_dependence_is_always_rejected(self):
        equal = run(v=add(S, V), y=S, profile=replace(PROFILE, minimum_normalized_determinant=F(1, 2)))
        self.assertEqual(equal.whole.measurement.basis.status, "joint")
        dependent = run(v=S, y=S, profile=replace(PROFILE, minimum_normalized_determinant=0))
        self.assertEqual(dependent.whole.measurement.basis.status, "dependent")

    def test_use_measured_input_coefficient_when_tolerance_allows_deviation(self):
        x = add(S, scale(V, 0.75))
        y = add(S, scale(V, 0.25))
        p = replace(PROFILE, mixture_mse_tolerance=F(1, 16))
        whole = run(x=x, y=y, profile=p).whole
        self.assertEqual((whole.status, whole.mixture_mse), ("measured", F(1, 16)))
        m = whole.measurement
        self.assertEqual(m.input_fit.noise_coefficient, F(3, 4))
        self.assertAlmostEqual(m.coherent_noise_attenuation_db, 10 * log10(9), places=12)
        zero_input = run(x=S, y=y, profile=replace(p, mixture_mse_tolerance=1)).whole.measurement
        self.assertEqual(zero_input.input_fit.noise_coefficient, 0)
        self.assertIsNone(zero_input.coherent_noise_attenuation_db)

    def test_mean_policy_affects_si_sdr_and_preserves_raw_attribution(self):
        y = add(S, scale(V, 0.25), DC)
        raw = run(y=y).whole.measurement
        centered = run(y=y, profile=replace(PROFILE, remove_mean=True)).whole.measurement
        self.assertEqual(raw.output_fit, centered.output_fit)
        self.assertEqual((centered.output_fit.noise_coefficient, centered.output_fit.unexplained_mse),
                         (F(1, 4), 1))
        self.assertEqual(raw.output_mean_square, centered.output_mean_square)
        self.assertEqual(raw.target.estimate.raw_mse, centered.target.estimate.raw_mse)
        self.assertAlmostEqual(centered.target.estimate.si_sdr_db, 10 * log10(16), places=12)
        self.assertAlmostEqual(raw.target.estimate.si_sdr_db, 10 * log10(F(16, 17)), places=12)

    def test_stereo_uses_exact_joint_raw_basis_and_per_channel_centering(self):
        channels = ("FL", "FR")
        clean = (S, V)
        noise = (V, S)
        x = tuple(add(s, v) for s, v in zip(clean, noise))
        y = tuple(add(s, scale(v, 0.25), bias)
                  for s, v, bias in zip(clean, noise, (DC, scale(DC, -2))))
        profile = replace(PROFILE, remove_mean=True)
        report = evaluate_denoising(
            track(x[0], "input", planes=x, channel_ids=channels),
            mapped(S, "target", planes=clean, channel_ids=channels),
            mapped(V, "noise", planes=noise, channel_ids=channels),
            mapped(y[0], "output", planes=y, channel_ids=channels),
            profile, interval=span(),
        )
        m = report.whole.measurement
        self.assertEqual((m.basis.target_energy, m.basis.noise_energy), (8, 8))
        self.assertEqual((m.output_fit.target_coefficient, m.output_fit.noise_coefficient,
                          m.output_fit.unexplained_mse), (1, F(1, 4), F(5, 2)))
        self.assertAlmostEqual(m.target.estimate.si_sdr_db, 10 * log10(16), places=12)


class SupportFixtures(unittest.TestCase):
    def test_signed_maps_preserve_delay_and_reject_one_sample_coverage_loss(self):
        s, v = (0, 1, 0, 0), (1, 0, 0, 0)
        x, y = add(s, v), add(s, scale(v, 0.25))
        for lag in (-3, 3):
            with self.subTest(lag=lag):
                output = mapped(y, "output", start=B + lag, offset=lag)
                def evaluate(candidate):
                    return evaluate_denoising(
                        track(x, "input"), mapped(s, "target"), mapped(v, "noise"), candidate, PROFILE,
                        interval=span(), processing_delay_samples=F(7, 2),
                    )

                exact = evaluate(output)
                self.assertEqual(exact.processing_delay_samples, F(7, 2))
                self.assertEqual(exact.output.offset_samples, lag)
                self.assertEqual(exact.whole.coverage.paired_support, (span(),))
                self.assertAlmostEqual(exact.whole.measurement.target.estimate.si_sdr_db,
                                       10 * log10(16), places=12)
                wrong = evaluate(replace(output, offset_samples=lag - 1)).whole
                self.assertEqual((wrong.status, wrong.coverage.paired_support), ("incomplete_support", (span(1),)))
                self.assertEqual(wrong.mixture_mse, 0)
                self.assertIsNone(wrong.measurement)

    def test_internal_gap_remains_missing_instead_of_an_observed_zero(self):
        x = add(S, V)
        y = add(S, scale(V, 0.25))
        outage = mapped(y, "output", start=B + 1, offset=1, blocks=((0, 1), (2, 4)))
        zero_fill = mapped(y[:1] + (0,) + y[2:], "output", start=B + 1, offset=1)
        def evaluate(output):
            return evaluate_denoising(
                track(x, "input"), mapped(S, "target"), mapped(V, "noise"), output, PROFILE,
                interval=span(), diagnostic_windows=(span(2, 4),),
            )

        missing = evaluate(outage)
        filled = evaluate(zero_fill)
        self.assertEqual(missing.whole.coverage.paired_support, (span(0, 1), span(2, 4)))
        self.assertEqual((missing.whole.status, missing.whole.mixture_mse), ("incomplete_support", 0))
        self.assertIsNone(missing.whole.measurement)
        self.assertEqual(filled.whole.coverage.paired_support, (span(),))
        self.assertEqual(filled.whole.measurement.target.estimate.raw_mse, F(19, 64))
        self.assertEqual(missing.diagnostics[0], filled.diagnostics[0])

    def test_adjacent_chunks_and_source_maps_preserve_measurement(self):
        x = add(S, V)
        y = add(S, scale(V, 0.25))
        reference = run(y=y).whole
        mapped_report = evaluate_denoising(
            track(x, "input", blocks=((0, 1), (1, 4))),
            mapped(S, "target", start=B+2, offset=2, blocks=((0, 2), (2, 4))),
            mapped(V, "noise", start=B-4, offset=-4),
            mapped(y, "output", start=B+3, offset=3, blocks=((0, 3), (3, 4))),
            PROFILE, interval=span(),
        )
        self.assertEqual(mapped_report.whole, reference)

    def test_reference_gap_withholds_mixture_qualification_and_paired_score(self):
        x = add(S, V)
        missing = evaluate_denoising(
            track(x, "input"), mapped(S, "target"), mapped(V, "noise", blocks=((1, 4),)),
            mapped(S, "output"), PROFILE, interval=span(),
        ).whole
        self.assertEqual(missing.status, "incomplete_support")
        self.assertEqual((missing.coverage.construction_frames, missing.coverage.paired_frames), (3, 3))
        self.assertIsNone(missing.mixture_mse)
        self.assertIsNone(missing.measurement)

    def test_mix_mismatch_uses_raw_support_and_scopes_diagnostic_window(self):
        good = add(S, V)
        bad = add(good, DC)
        profile = replace(PROFILE, remove_mean=True)
        report = run(s=S+S, v=V+V, x=good+bad, y=S+S, profile=profile, windows=(span(0, 4), span(4, 8)))
        self.assertEqual((report.whole.status, report.whole.mixture_mse), ("mixture_mismatch", F(1, 2)))
        self.assertIsNone(report.whole.measurement)
        self.assertEqual((report.diagnostics[0].status, report.diagnostics[1].status),
                         ("measured", "mixture_mismatch"))
        self.assertEqual(report.diagnostics[1].mixture_mse, 1)

    def test_incompatible_clocks_levels_or_channel_layouts_are_rejected(self):
        stereo = ("FL", "FR")
        layouts = (
            {"channel_ids": ("FR", "FL")}, {"clock_domain": "other"},
            {"rate_hz": F(44_100)}, {"units": "Volts"},
        )
        mix = track(S, "input", planes=(add(S, V), add(V, W)), channel_ids=stereo)
        target = mapped(S, "target", planes=(S, V), channel_ids=stereo)
        noise = mapped(V, "noise", planes=(V, W), channel_ids=stereo)
        for changed in layouts:
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError, "ordered channels"):
                config = {"channel_ids": stereo} | changed
                output = mapped(S, "output", planes=(S, V), **config)
                evaluate_denoising(mix, target, noise, output, PROFILE, interval=span())

    def test_reject_invalid_profile_interval_map_and_delay(self):
        with self.assertRaisesRegex(ValueError, "floor"):
            replace(PROFILE, minimum_normalized_determinant=F(3, 2))
        with self.assertRaisesRegex(ValueError, "finite"):
            replace(PROFILE, mixture_mse_tolerance=inf)
        with self.assertRaisesRegex(ValueError, "offset"):
            mapped(S, "target", offset=True)
        with self.assertRaisesRegex(ValueError, "alignment"):
            replace(mapped(V, "noise"), alignment_id="")
        with self.assertRaisesRegex(ValueError, "diagnostic"):
            run(windows=(span(0, 5),))
        with self.assertRaisesRegex(ValueError, "delay"):
            evaluate_denoising(
                track(add(S, V), "input"), mapped(S, "target"), mapped(V, "noise"),
                mapped(S, "output"), PROFILE, interval=span(), processing_delay_samples=-1,
            )
