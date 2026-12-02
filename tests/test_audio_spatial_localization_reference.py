"""Geometry, timing, and ambiguity fixtures for measured source localization."""

from dataclasses import replace
from fractions import Fraction as F
from math import sqrt
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in ("audio-spatial-localization", "audio-cross-correlation", "audio-stereo-correlation",
              "audio-oscilloscope"):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_cross_correlation import LagProfile, correlate_captures
from reference_oscilloscope import CaptureWindow, ScopeEpoch
from reference_spatial_localization import (
    LocalizationProfile, Receiver, RequiredPair, SourceDirection, SourcePosition, localize_sources,
)


RATE = F(48_000)
SPEED = F(343)
ORIGIN = 2**60 + 23
PROBE = (1, -1, 1, 1, -1, -1, 1)
PAIR = RequiredPair("i", "j", F(1, 2), F(1, 2))
ARRAY = Receiver("i", (0, 0)), Receiver("j", (F(1, 5), 0))
FRONT = SourceDirection((1, sqrt(3)))
BACK = SourceDirection((1, -sqrt(3)))
BROADSIDE = SourceDirection((0, 1))


def pcm_at(index, sequence=PROBE):
    return (0,) * index + sequence + (0,) * (128 - index - len(sequence))


def shot(planes, labels=("i", "j")):
    epoch = ScopeEpoch("sweep", ORIGIN, RATE, "array clock", "microphones", "V", labels)
    return CaptureWindow(epoch, ORIGIN, planes)


def profile(receivers=ARRAY, pairs=(PAIR,), **gates):
    return LocalizationProfile(receivers, pairs, SPEED, 60, **gates)


def lags(evidence):
    return tuple(item.corrected_samples for item in evidence.hypotheses)


def near_grid():
    receivers = (Receiver("i", (-F(3, 10), 0)), Receiver("j", (F(3, 10), 0)),
                 Receiver("k", (0, F(3, 20))))
    pairs = PAIR, RequiredPair("i", "k", F(1, 2), F(1, 2)), RequiredPair("j", "k", F(1, 2), F(1, 2))
    candidates = SourcePosition((0, F(2, 5))), SourcePosition((0, -F(2, 5)))
    return receivers, pairs, candidates


def periodic_planes(size):
    q = sqrt(3) / 2
    cycle = (1, q, .5, 0, -.5, -q, -1, -q, -.5, 0, .5, q)
    return (tuple(cycle[n % 12] for n in range(size)),
            tuple(cycle[(n + 14) % 12] for n in range(size)))


class TimingTests(unittest.TestCase):
    def test_broadband_far_field_preserves_front_and_back_candidates(self):
        captured = shot((pcm_at(55), pcm_at(41)))
        result = localize_sources(captured, (FRONT, BACK, BROADSIDE), profile=profile())
        self.assertEqual(result.status, "ambiguous")
        self.assertEqual(tuple(row.candidate for row in result.supported), (FRONT, BACK))
        self.assertEqual(lags(result.evidence[0]), (-14,))
        self.assertFalse(result.evidence[0].hypotheses[0].on_search_edge)
        for candidate in result.supported:
            fitted = candidate.pairs[0]
            self.assertAlmostEqual(float(fitted.projection.approximate_samples), -13.9941690962, places=9)
            self.assertAlmostEqual(float(fitted.approximate_minimum_residual_samples), .0058309038, places=9)
        self.assertEqual(result.epoch, captured.epoch)
        self.assertEqual(result.capture_interval, (ORIGIN, ORIGIN + 128))

    def test_calibration_shifts_raw_bounds_and_reverses_with_channel_order(self):
        captured = shot((pcm_at(45), pcm_at(55)), labels=("j", "i"))
        receivers = ARRAY[0], replace(ARRAY[1], latency_samples=4)
        reversed_pair = RequiredPair("j", "i", F(1, 2), F(1, 2))
        for pair, expected_bounds, raw, corrected, offset in (
            (PAIR, (-24, 32), -10, -14, 4),
            (reversed_pair, (-32, 24), 10, 14, -4),
        ):
            with self.subTest(pair=pair):
                result = localize_sources(captured, (FRONT,), profile=profile(receivers, (pair,)))
                evidence, = result.evidence
                peak, = evidence.hypotheses
                self.assertEqual(result.status, "single_supported_candidate")
                self.assertEqual(evidence.raw_search_bounds, expected_bounds)
                self.assertEqual(evidence.calibration_difference_samples, offset)
                self.assertEqual((peak.observation.delay_samples, peak.corrected_samples), (raw, corrected))
                self.assertEqual(peak.observation.measurement_interval[0] -
                                 peak.observation.reference_interval[0], raw)

    def test_integer_endpoint_and_one_exact_step_below_it(self):
        unit = F(343, 10_000)
        second = Receiver("j", (3 * unit, 4 * unit))
        pair = replace(PAIR, search_margin_samples=0, fit_tolerance_samples=0)
        endfire = SourceDirection((-3, -4))
        captured = shot((pcm_at(55), pcm_at(79)))
        cropped = (ORIGIN + 30, ORIGIN + 95)
        result = localize_sources(captured, (endfire,), profile=profile((ARRAY[0], second), (pair,)),
                                  reference_interval=cropped)
        evidence, = result.evidence
        self.assertEqual(evidence.nominal_bound_squared_samples, 576)
        self.assertEqual(evidence.raw_search_bounds, (-24, 24))
        self.assertEqual(lags(evidence), (24,))
        self.assertEqual(evidence.hypotheses[0].observation.local_lag, 54)
        self.assertTrue(evidence.hypotheses[0].on_search_edge)
        self.assertTrue(evidence.hypotheses[0].within_nominal_bound)
        self.assertEqual(result.supported[0].pairs[0].approximate_minimum_residual_samples, 0)

        factor = 1 - F(1, 10**400)
        shorter = replace(second, position_m=(3 * unit * factor, 4 * unit * factor))
        result = localize_sources(captured, (endfire,), profile=profile((ARRAY[0], shorter), (pair,)),
                                  reference_interval=cropped)
        self.assertEqual(result.evidence[0].raw_search_bounds, (-23, 23))
        self.assertEqual(result.supported, ())

    def test_nominal_and_margin_bounds_and_fractional_calibration(self):
        captured = shot((pcm_at(55), pcm_at(83)))
        endfire = SourceDirection((-1, 0))
        default = localize_sources(captured, (endfire,), profile=profile())
        evidence, = default.evidence
        self.assertEqual(evidence.raw_search_bounds, (-28, 28))
        self.assertEqual(lags(evidence), (28,))
        self.assertFalse(evidence.hypotheses[0].within_nominal_bound)
        self.assertEqual(default.status, "single_supported_candidate")
        nominal = profile(pairs=(replace(PAIR, search_margin_samples=0),))
        no_margin = localize_sources(captured, (endfire,), profile=nominal)
        self.assertEqual(no_margin.evidence[0].raw_search_bounds, (-27, 27))
        shifted = ARRAY[0], replace(ARRAY[1], latency_samples=F(3, 4))
        adapted = localize_sources(captured, (endfire,), profile=profile(shifted))
        self.assertEqual(adapted.evidence[0].raw_search_bounds, (-27, 29))
        self.assertEqual(lags(adapted.evidence[0]), (F(109, 4),))

    def test_empty_physical_search_and_empty_observed_search(self):
        captured = shot((pcm_at(55), pcm_at(55)))
        no_margin = replace(PAIR, search_margin_samples=0)
        for receiver, expected in ((Receiver("j", (SPEED / (10 * RATE), 0), F(1, 2)), None),
                                   (replace(ARRAY[1], latency_samples=1_000), (973, 1027))):
            with self.subTest(receiver=receiver):
                fitted = localize_sources(captured, (BROADSIDE,),
                                           profile=profile((ARRAY[0], receiver), (no_margin,)))
                self.assertEqual(fitted.status, "insufficient_pair_evidence")
                self.assertEqual(fitted.evidence[0].status, "empty_search")
                self.assertEqual(fitted.evidence[0].raw_search_bounds, expected)

    def test_different_epoch_and_unobserved_reference_interval_are_rejected(self):
        captured = shot((pcm_at(55), pcm_at(41)))
        replaced = replace(captured, epoch=replace(captured.epoch, epoch_id="other"))
        with self.assertRaisesRegex(ValueError, "must share"):
            correlate_captures(captured, replaced, LagProfile((-28, 28), 60),
                               reference_channel="i", measurement_channel="j")
        for bounds in ((ORIGIN - 1, ORIGIN + 80), (ORIGIN + 50, ORIGIN + 129), (ORIGIN + 40, ORIGIN + 40)):
            with self.subTest(bounds=bounds), self.assertRaisesRegex(ValueError, "observed capture"):
                localize_sources(captured, (FRONT,), profile=profile(), reference_interval=bounds)


class GeometryTests(unittest.TestCase):
    def test_near_field_mirror_and_additional_pair(self):
        receivers, pairs, candidates = near_grid()
        raw = shot((pcm_at(55), pcm_at(55), pcm_at(20)), labels=("i", "j", "k"))
        first = localize_sources(raw, candidates, profile=profile(receivers, pairs[:1]))
        self.assertEqual(first.status, "ambiguous")
        self.assertEqual(tuple(row.candidate for row in first.supported), candidates)

        full = localize_sources(raw, candidates, profile=profile(receivers, pairs))
        self.assertEqual(full.status, "single_supported_candidate")
        self.assertEqual(tuple(row.candidate for row in full.supported), candidates[:1])
        self.assertEqual(tuple(map(lags, full.evidence)), ((0,), (-35,), (-35,)))
        self.assertAlmostEqual(float(full.candidates[0].pairs[1].projection.approximate_samples),
                               -12_000 / 343, places=12)
        self.assertAlmostEqual(float(full.candidates[1].pairs[1].projection.approximate_samples),
                               2_400 / 343, places=12)
        ab, ac, bc = (item.hypotheses[0].corrected_samples for item in full.evidence)
        self.assertEqual(ab + bc - ac, 0)

        incompatible = localize_sources(raw, candidates[1:], profile=profile(receivers, pairs))
        self.assertEqual(incompatible.status, "no_supported_candidate")

    def test_missing_or_silent_pair_retains_supported_diagnostics(self):
        receivers, pairs, candidates = near_grid()
        full_profile = profile(receivers, pairs)
        for captured, state in (
            (shot((pcm_at(55), pcm_at(55))), "missing_channel"),
            (shot((pcm_at(55), pcm_at(55), (0,) * 128), ("i", "j", "k")), "no_qualified_lag"),
        ):
            with self.subTest(state=state):
                result = localize_sources(captured, candidates, profile=full_profile)
                self.assertEqual(result.status, "insufficient_pair_evidence")
                self.assertEqual(result.supported, ())
                self.assertEqual(len(result.candidates), 2)
                self.assertEqual(tuple(item.status for item in result.evidence), ("qualified", state, state))
                self.assertTrue(all(item.pairs[0].matches for item in result.candidates))
                self.assertIsNone(result.candidates[0].pairs[1].approximate_minimum_residual_samples)

    def test_near_field_far_range_preserves_tiny_distance_difference(self):
        captured = shot((pcm_at(55), pcm_at(55)))
        distant_above_i = SourcePosition((0, 10**400))
        pair = replace(PAIR, fit_tolerance_samples=0)
        result = localize_sources(captured, (distant_above_i,), profile=profile(pairs=(pair,)))
        fitted = result.candidates[0].pairs[0]
        self.assertEqual(fitted.projection.compare(0), 1)
        self.assertGreater(fitted.projection.approximate_samples, 0)
        self.assertGreater(fitted.approximate_minimum_residual_samples, 0)
        self.assertEqual(result.status, "no_supported_candidate")

    def test_near_field_tolerance_uses_unrounded_distance_difference(self):
        spacing = SPEED / RATE
        receivers = ARRAY[0], Receiver("j", (spacing, 0))
        exact = SourcePosition((3 * spacing / 4, 0))
        epsilon = F(1, 10**80)
        outside = SourcePosition((3 * spacing / 4 + epsilon, 0))
        result = localize_sources(shot((pcm_at(55), pcm_at(55))), (exact, outside),
                                  profile=profile(receivers))
        self.assertEqual(result.candidates[0].pairs[0].projection.compare(-F(1, 2)), 0)
        self.assertEqual(result.candidates[1].pairs[0].projection.compare(-F(1, 2)), -1)
        self.assertEqual(tuple(item.candidate for item in result.supported), (exact,))

    def test_small_residual_survives_rounded_projection_at_nonzero_lag(self):
        spacing = 2 * SPEED / RATE
        receivers = ARRAY[0], Receiver("j", (spacing, 0))
        epsilon = F(1, 10**80)
        pair = replace(PAIR, fit_tolerance_samples=0)
        for sign in (-1, 1):
            with self.subTest(sign=sign):
                center = spacing / 4 if sign == 1 else 3 * spacing / 4
                candidate = SourcePosition((center - sign * epsilon, 0))
                captured = shot((pcm_at(55), pcm_at(55 + sign)))
                result = localize_sources(captured, (candidate,), profile=profile(receivers, (pair,)))
                fitted = result.candidates[0].pairs[0]
                self.assertEqual(fitted.projection.approximate_samples, sign)
                self.assertEqual(fitted.projection.compare(sign), sign)
                expected = float(2 * epsilon * RATE / SPEED)
                self.assertAlmostEqual(float(fitted.approximate_minimum_residual_samples) / expected, 1)
                self.assertEqual(result.status, "no_supported_candidate")


class EvidenceTests(unittest.TestCase):
    def test_periodic_ties_use_the_same_absolute_reference_support(self):
        captured = shot(periodic_planes(128))
        expected = -26, -14, -2, 10, 22
        bound = RATE * F(1, 5) / SPEED
        x = tuple(-lag / bound for lag in expected)
        directions = tuple(SourceDirection((component, sqrt(1 - float(component**2)))) for component in x)
        cropped = ORIGIN + 32, ORIGIN + 92
        fitted = localize_sources(captured, directions, profile=profile(), reference_interval=cropped)
        evidence, = fitted.evidence
        self.assertEqual(fitted.status, "ambiguous")
        self.assertEqual(lags(evidence), expected)
        self.assertEqual(tuple(row.candidate for row in fitted.supported), directions)
        self.assertEqual(fitted.reference_interval, cropped)
        for hypothesis in evidence.hypotheses:
            row = hypothesis.observation
            self.assertEqual(row.reference_interval, cropped)
            self.assertEqual(row.measurement_interval, tuple(edge + row.delay_samples for edge in cropped))
            self.assertEqual(row.score.rank_value, 1)

    def test_both_nearest_hypotheses_match_at_equal_tolerance(self):
        captured = shot(periodic_planes(192))
        geometry = ARRAY[0], Receiver("j", (52 * SPEED / RATE, 0))
        direction = SourceDirection((5, 12))
        cropped = ORIGIN + 60, ORIGIN + 132
        pair = replace(PAIR, fit_tolerance_samples=6)
        run = localize_sources(captured, (direction,), profile=profile(geometry, (pair,)),
                               reference_interval=cropped)
        fitted = run.candidates[0].pairs[0]
        self.assertEqual(fitted.projection.compare(-20), 0)
        self.assertEqual(tuple(item.corrected_samples for item in fitted.nearest), (-26, -14))
        self.assertEqual(fitted.matches, fitted.nearest)
        self.assertEqual(fitted.approximate_minimum_residual_samples, 6)
        narrower = replace(pair, fit_tolerance_samples=6 - F(1, 10**50))
        run = localize_sources(captured, (direction,), profile=profile(geometry, (narrower,)),
                               reference_interval=cropped)
        self.assertEqual(run.status, "no_supported_candidate")

    def test_score_floor_and_slack_use_squared_cosine_with_inclusive_edges(self):
        signal = pcm_at(55, (1, 1))
        captured = shot((signal, signal))
        broad = profile(minimum_squared_cosine=F(1, 4), squared_cosine_slack=F(3, 4))
        expected = localize_sources(captured, (BROADSIDE,), profile=broad)
        self.assertEqual(lags(expected.evidence[0]), (-1, 0, 1))
        for tighter in (replace(broad, minimum_squared_cosine=F(26, 100)),
                        replace(broad, squared_cosine_slack=F(74, 100))):
            actual = localize_sources(captured, (BROADSIDE,), profile=tighter)
            self.assertEqual(lags(actual.evidence[0]), (0,))
        silent = localize_sources(captured, (BROADSIDE,), profile=replace(broad, power_floor=1))
        self.assertEqual(silent.evidence[0].status, "no_qualified_lag")

    def test_absolute_peak_rule_preserves_inversion(self):
        signal = pcm_at(55, (1, 1))
        captured = shot((signal, tuple(-value for value in signal)))
        positive = localize_sources(captured, (BROADSIDE,), profile=profile())
        self.assertEqual(positive.status, "insufficient_pair_evidence")
        absolute = localize_sources(captured, (BROADSIDE,), profile=profile(peak_rule="absolute"))
        self.assertEqual(absolute.status, "single_supported_candidate")
        peak, = absolute.evidence[0].hypotheses
        self.assertEqual(peak.observation.score.rank_value, -1)

    def test_duplicate_directions_invalid_geometry_and_mixed_models(self):
        captured = shot((pcm_at(55), pcm_at(41)))
        for candidates in ((), (FRONT, SourcePosition((0, 1))),
                           (SourceDirection((5, 12)), SourceDirection((10, 24)))):
            with self.subTest(candidates=candidates), self.assertRaises(ValueError):
                localize_sources(captured, candidates, profile=profile())
        reversed_pair = RequiredPair("j", "i", 1)
        receivers, _, _ = near_grid()
        with self.assertRaisesRegex(ValueError, "once"):
            profile(receivers, (PAIR, reversed_pair))
        with self.assertRaisesRegex(ValueError, "positive receiver spacing"):
            profile((ARRAY[0], Receiver("j", (0, 0))))
        with self.assertRaises(ValueError):
            SourceDirection((0, 0))
        for changes in ({"sound_speed_m_s": 0}, {"minimum_pairs": 0}, {"minimum_squared_cosine": 2}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(profile(), **changes)


if __name__ == "__main__":
    unittest.main()
