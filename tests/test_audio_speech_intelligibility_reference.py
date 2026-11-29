"""Transcript counts, clocked pairing, and analytic modulation fixtures."""

from dataclasses import replace
from fractions import Fraction as F
from math import cos, exp, expm1, fsum, hypot, isclose, pi, sin, sqrt
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in (
    "audio-speech-intelligibility", "audio-cross-correlation", "audio-stereo-correlation",
    "audio-event-segmentation", "audio-oscilloscope", "audio-pitch-tracking",
    "audio-tuning-analysis",
):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_event_segmentation import FeatureFrame, FeatureGrid
from reference_oscilloscope import ScopeEpoch
from reference_speech_intelligibility import (
    EnvelopeTrack, TranscriptTrial, WordCounts, correlate_envelopes,
    score_recognizer, single_band_modulation,
)
from reference_tuning_analysis import TuningSupport


RATE = 16_000
START = 2**60 + 62


def trial(identifier, reference, hypothesis, reason=None):
    return TranscriptTrial(identifier, tuple(reference.split()),
                           None if hypothesis is None else tuple(hypothesis.split()), reason)


def score(*trials):
    return score_recognizer(trials, condition_id="synthetic condition",
                            recognizer_id="transcript fixture", normalization_id="whitespace")


def track(values, *, role="clean", start=START, hop=1, window=1,
          clock="aligned clock", rate=RATE, utterance_id="pair A", profile="band envelope"):
    epoch = ScopeEpoch("test epoch", 0, F(rate), clock, role, "PCM", ("speech",))
    grid = FeatureGrid(epoch, window, hop, profile, ("relative amplitude",), start)
    frames = []
    for index, value in enumerate(values):
        left = grid.start_sample(index)
        end = left + window
        support = TuningSupport(epoch, left, end, end if value is not None else left,
                                end if value is not None else None)
        frames.append(FeatureFrame(grid, index, support, None if value is None else (value,)))
    return EnvelopeTrack(utterance_id, grid, "speech", tuple(frames))


def compare(clean, degraded, *, offset=3, count=4, first=0):
    return correlate_envelopes(clean, degraded, alignment_id="known probe alignment",
                               offset_samples=offset, first_reference_index=first, frame_count=count)


def modulation(**overrides):
    parameters = dict(modulation_hz=4, time_constant_seconds=F(1, 10), sample_rate_hz=RATE)
    parameters.update(overrides)
    return single_band_modulation(**parameters)


class RecognizerTests(unittest.TestCase):
    def test_direction_of_reference_and_hypothesis(self):
        normal = trial("forward", "turn on the light", "turn on a light now")
        reverse = trial("reverse", "turn on a light now", "turn on the light")
        result = score(normal, reverse)
        forward, backward = (row.counts for row in result.utterances)
        self.assertEqual(forward, WordCounts(3, 1, 0, 1))
        self.assertEqual(backward, WordCounts(3, 1, 1, 0))
        self.assertEqual(forward.word_error_rate, F(1, 2))
        self.assertEqual(backward.word_error_rate, F(2, 5))
        self.assertEqual(forward.hypothesis_words, 5)
        self.assertEqual(backward.hypothesis_words, 4)

    def test_keep_rates_above_one_and_pool_raw_counts(self):
        cases = (
            trial("substitution and insertion", "turn on the light", "turn on a light now"),
            trial("insertions", "light", "light then keep reading"),
            trial("empty reference", "", "uh now"),
        )
        result = score(*cases)
        self.assertEqual(result.condition_id, "synthetic condition")
        self.assertEqual(result.recognizer_id, "transcript fixture")
        self.assertEqual(result.normalization_id, "whitespace")
        self.assertEqual(result.utterances[1].counts.word_error_rate, 3)
        self.assertEqual(result.utterances[2].counts, WordCounts(insertions=2))
        self.assertIsNone(result.utterances[2].counts.word_error_rate)
        self.assertEqual(result.counts, WordCounts(4, 1, 0, 6))
        self.assertEqual(result.counts.word_error_rate, F(7, 5))

    def test_zero_corpus_denominator_retains_insertions(self):
        for rows, insertions in (
            ((), 0),
            ((trial("empty", "", ""),), 0),
            ((trial("silent target", "", "uh now"),), 2),
        ):
            with self.subTest(insertions=insertions, rows=rows):
                result = score(*rows)
                self.assertEqual(result.counts, WordCounts(insertions=insertions))
                self.assertIsNone(result.counts.word_error_rate)

    def test_unavailable_hypothesis_and_observed_omissions(self):
        result = score(
            trial("missing", "turn on the light", None, "capture gap"),
            trial("observed empty", "turn on the light", ""),
            trial("observed truncated", "turn on the light", "turn on"),
        )
        missing, empty, truncated = result.utterances
        self.assertIsNone(missing.counts)
        self.assertEqual(missing.trial.exclusion_reason, "capture gap")
        self.assertEqual(result.excluded_reference_words, 4)
        self.assertEqual(empty.counts, WordCounts(deletions=4))
        self.assertEqual(truncated.counts, WordCounts(2, 0, 2, 0))
        self.assertEqual(result.counts.reference_words, 8)
        self.assertEqual(result.counts.word_error_rate, F(3, 4))

    def test_utterance_boundaries_keep_errors(self):
        result = score(trial("one", "alpha", ""), trial("two", "beta", "alpha beta"))
        self.assertEqual(result.counts, WordCounts(1, 0, 1, 1))
        self.assertEqual(result.counts.word_error_rate, 1)

    def test_use_declared_tie_order_and_explicit_tokens(self):
        result = score(trial("tie", "red blue", "blue red"))
        self.assertEqual(result.counts, WordCounts(substitutions=2))
        tokens = ["Light"]
        explicit = TranscriptTrial("case", tokens, ("light",))
        tokens[0] = "light"
        self.assertEqual(score(explicit).counts, WordCounts(substitutions=1))

    def test_reject_ambiguous_trials_and_excess_alignment_work(self):
        repeated = trial("repeat", "a", "a")
        long_tokens = ("a",) * 512
        for operation in (
            lambda: score(repeated, repeated),
            lambda: trial("missing reason", "light", None),
            lambda: trial("excluded observed", "light", "", "unexpected exclusion"),
            lambda: TranscriptTrial("raw text", "light", ("light",)),
            lambda: TranscriptTrial("blank token", (" ",), ()),
            lambda: TranscriptTrial("long", long_tokens + ("a",), ()),
            lambda: score(*(TranscriptTrial(str(i), long_tokens, long_tokens) for i in range(4))),
        ):
            with self.subTest(operation=operation):
                with self.assertRaises(ValueError):
                    operation()


class EnvelopeTests(unittest.TestCase):
    def setUp(self):
        self.clean = track((1, 3, 2, 4))
        self.degraded = track((2, 6, 4, 8), role="output", start=START + 3)

    def test_signed_delay_preserves_large_exact_indices(self):
        for offset in (3, -3):
            with self.subTest(offset=offset):
                degraded = track((2, 6, 4, 8), role="output", start=START + offset)
                result = compare(self.clean, degraded, offset=offset)
                self.assertEqual(result.status, "measured")
                self.assertEqual(result.available_pairs, 4)
                self.assertEqual(result.score.value, 1)
                self.assertEqual(result.alignment_id, "known probe alignment")
                self.assertEqual(tuple((pair.reference_start_sample, pair.degraded_start_sample)
                                       for pair in result.pairs),
                                 tuple((START + i, START + i + offset) for i in range(4)))

    def test_missing_frame_wrong_offset_and_partial_frame_hold_score(self):
        cases = (
            (self.degraded, 2, 0),
            (replace(self.degraded, frames=self.degraded.frames[:1] + self.degraded.frames[2:]), 3, 1),
            (track((2, None, 4, 8), role="output", start=START + 3), 3, 1),
        )
        for degraded, offset, missing in cases:
            with self.subTest(offset=offset, missing=missing):
                result = compare(self.clean, degraded, offset=offset)
                self.assertEqual(result.status, "incomplete_support")
                self.assertEqual(result.available_pairs, 3)
                self.assertFalse(result.pairs[missing].available)
                self.assertIsNone(result.score)
        self.assertIsNotNone(result.pairs[1].degraded_frame)
        self.assertIsNone(result.pairs[1].degraded_frame.support.ready_sample_exclusive)

    def test_missing_reference_or_outside_epoch_is_unavailable(self):
        no_clean = replace(self.clean, frames=())
        result = compare(no_clean, self.degraded)
        self.assertEqual((result.status, result.available_pairs), ("incomplete_support", 0))
        near_origin = track((1, 3, 2, 4), start=0)
        result = compare(near_origin, track((2, 6, 4, 8), start=0), offset=-1)
        self.assertEqual(result.pairs[0].degraded_start_sample, -1)
        self.assertEqual((result.status, result.available_pairs), ("incomplete_support", 3))

    def test_constant_and_one_pair_have_distinct_diagnostics(self):
        result = compare(self.clean, track((3, 3, 3, 3), start=START + 3))
        self.assertEqual((result.status, result.available_pairs), ("zero_variance", 4))
        self.assertIsNone(result.score)
        result = compare(self.clean, self.degraded, count=1)
        self.assertEqual((result.status, result.available_pairs), ("insufficient_pairs", 1))
        self.assertIsNone(result.score)

    def test_keep_correlation_sign_and_exact_centering(self):
        level = 10**60
        clean = track(tuple(F(level) + F(value, 2**60) for value in (1, 3, 2, 4)))
        degraded = track(tuple(level + value for value in (4, 2, 3, 1)), start=START + 3)
        result = compare(clean, degraded)
        self.assertEqual(result.status, "measured")
        self.assertEqual(result.score.rank_value, -1)
        self.assertEqual(result.score.value, -1)

    def test_use_frame_starts_on_a_longer_hop(self):
        clean = track((5, 1, 3, 2, 4), hop=3, window=6)
        degraded = track((2, 6, 4, 8), start=START + 7, hop=3, window=6)
        result = compare(clean, degraded, offset=4, first=1)
        self.assertEqual(result.score.value, 1)
        self.assertEqual(tuple(pair.degraded_start_sample for pair in result.pairs),
                         tuple(START + 7 + 3 * i for i in range(4)))
        with self.assertRaisesRegex(ValueError, "grid"):
            compare(clean, degraded, offset=5, first=1)

    def test_hold_mismatched_tracks_out_of_the_pair(self):
        for other in (
            track((2, 6, 4, 8), clock="other clock"),
            track((2, 6, 4, 8), rate=8_000),
            track((2, 6, 4, 8), utterance_id="other utterance"),
            track((2, 6, 4, 8), profile="another band"),
            track((2, 6, 4, 8), hop=2, window=2),
        ):
            with self.subTest(other=other.grid):
                with self.assertRaises(ValueError):
                    compare(self.clean, other)
        with self.assertRaisesRegex(ValueError, "strictly"):
            replace(self.clean, frames=self.clean.frames[:1] * 2)


class ModulationTests(unittest.TestCase):
    def test_known_continuous_discrete_noisy_and_finite_values(self):
        result = modulation(speech_power=4, noise_power=1, finite_terms=32_000)
        self.assertAlmostEqual(result.continuous_magnitude, 0.36969784757, places=11)
        self.assertAlmostEqual(result.discrete_magnitude, 0.36969788558, places=11)
        self.assertAlmostEqual(result.finite_magnitude, 0.36969788482, places=11)
        self.assertAlmostEqual(result.relative_continuous_magnitude, 0.29575827806, places=11)
        self.assertAlmostEqual(result.omitted_mass, exp(-20), places=18)
        self.assertEqual(result.speech_power_fraction, F(4, 5))
        self.assertGreater(result.discrete_magnitude, result.continuous_magnitude)

    def test_finite_complex_sum_at_a_noninteger_number_of_cycles(self):
        result = modulation(modulation_hz=13, time_constant_seconds=F(1, 50), finite_terms=219)
        delta = 1 / (RATE * float(result.time_constant_seconds))
        angle = 2 * pi * float(result.modulation_hz) / RATE
        weights = tuple(-expm1(-delta) * exp(-delta * i) for i in range(result.finite_terms))
        direct = hypot(
            fsum(weight * cos(angle * i) for i, weight in enumerate(weights)),
            fsum(weight * sin(-angle * i) for i, weight in enumerate(weights)),
        )
        self.assertTrue(isclose(result.finite_magnitude, direct, rel_tol=1e-14))
        self.assertLessEqual(abs(result.finite_magnitude - result.discrete_magnitude), result.omitted_mass)

    def test_power_scaling_and_optional_finite_result(self):
        first = modulation(speech_power=4, noise_power=1)
        second = modulation(speech_power=40, noise_power=10)
        self.assertEqual(first.relative_continuous_magnitude, second.relative_continuous_magnitude)
        self.assertEqual(first.relative_discrete_magnitude, second.relative_discrete_magnitude)
        self.assertIsNone(first.finite_magnitude)
        self.assertIsNone(first.omitted_mass)

    def test_dc_and_nyquist_keep_the_finite_tail_phase(self):
        dc = modulation(modulation_hz=0, sample_rate_hz=2, time_constant_seconds=1, finite_terms=2)
        nyquist = modulation(modulation_hz=1, sample_rate_hz=2, time_constant_seconds=1, finite_terms=2)
        one = modulation(modulation_hz=1, sample_rate_hz=2, time_constant_seconds=1, finite_terms=1)
        gap = -expm1(-0.5)
        self.assertEqual(dc.continuous_magnitude, 1)
        self.assertEqual(dc.discrete_magnitude, 1)
        self.assertAlmostEqual(dc.finite_magnitude, -expm1(-1), places=15)
        self.assertAlmostEqual(nyquist.finite_magnitude, gap**2, places=15)
        self.assertAlmostEqual(one.finite_magnitude, gap, places=15)

    def test_avoid_underflow_in_ratio_and_keep_large_index_phase(self):
        time_constant = 10**400
        both_small = modulation(modulation_hz=F(1, time_constant), time_constant_seconds=time_constant)
        expected = 1 / sqrt(1 + (2 * pi)**2)
        self.assertAlmostEqual(both_small.continuous_magnitude, expected, places=15)
        self.assertAlmostEqual(both_small.discrete_magnitude, expected, places=15)
        fast = modulation(time_constant_seconds=F(1, time_constant), finite_terms=1)
        self.assertEqual(fast.discrete_magnitude, 1)
        self.assertEqual(fast.finite_magnitude, 1)

        for odd in (False, True):
            large = modulation(modulation_hz=1, sample_rate_hz=2, time_constant_seconds=2**60,
                               finite_terms=2**60 + odd)
            ratio = large.finite_magnitude / large.discrete_magnitude
            self.assertAlmostEqual(ratio, 1 + (1 if odd else -1) * exp(-0.5), places=15)

    def test_validate_physical_input_domains(self):
        for kw in (
            {"modulation_hz": -1}, {"modulation_hz": 8_001},
            {"time_constant_seconds": 0}, {"sample_rate_hz": 0},
            {"speech_power": 0}, {"noise_power": -1}, {"finite_terms": 0},
            {"finite_terms": True}, {"modulation_hz": float("nan")},
        ):
            with self.subTest(kw=kw):
                with self.assertRaises(ValueError):
                    modulation(**kw)


if __name__ == "__main__":
    unittest.main()
