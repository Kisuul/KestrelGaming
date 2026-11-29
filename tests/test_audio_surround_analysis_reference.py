"""Independent surround route, power, and comparison fixtures."""

from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in ("audio-surround-analysis", "audio-channel-mapping", "audio-oscilloscope"):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_channel_mapping import (
    ChannelLayout, ChannelMatrix, from_wave_mask, identity_matrix, reorder_matrix, unassigned_layout,
)
from reference_oscilloscope import CaptureWindow, ScopeEpoch
from reference_surround_analysis import LabeledCapture, SurroundRoute, analyze_surround


ORIGIN = 2**60 + 17
SOURCE = "decoded bed"
OUTPUT = "stereo bus"
SIDE = from_wave_mask(0x60F, 6)
BACK = from_wave_mask(0x3F, 6)
STEREO = ChannelLayout(("FL", "FR"))
MONO = ChannelLayout(("FC",))
SUB = unassigned_layout(1)
MATRIX = ChannelMatrix(SIDE, STEREO, ((1, 0, F(1, 2), 0, F(1, 2), 0),
                                      (0, 1, F(1, 2), 0, 0, F(1, 2))),
                       "teaching downmix", allow_drop=True, allow_possible_peak_gain=True)
ROUTE = SurroundRoute(MATRIX, SOURCE, OUTPUT)


def capture(layout, planes, *, tap=SOURCE, start=ORIGIN, **clock_fields):
    labels = layout.labels
    epoch = ScopeEpoch("fixture", ORIGIN, F(48_000), "interface clock", tap, "PCM units", labels)
    return LabeledCapture(layout, CaptureWindow(replace(epoch, **clock_fields), start, planes))


def unit_source(label):
    return capture(SIDE, tuple((int(item == label),) for item in SIDE.labels))


def rendered_basis(analysis):
    return tuple(plane[0] for plane in analysis.predicted.window.planes)


class RoutingTests(unittest.TestCase):
    def test_basis_probes_preserve_labels_gain_exclusions_and_clock(self):
        labels = ("FL", "FR", "FC", "LFE", "SL", "SR")
        expected = ((1, 0), (0, 1), (.5, .5), (0, 0), (.5, 0), (0, .5))
        self.assertEqual(SIDE.labels, labels)
        for name, pair in zip(labels, expected):
            with self.subTest(name=name):
                source = unit_source(name)
                result = analyze_surround(source, ROUTE)
                self.assertEqual(rendered_basis(result), pair)
                self.assertEqual(result.dropped_source_labels, ("LFE",))
                self.assertEqual(result.silent_target_labels, ())
                self.assertEqual(result.predicted.window.epoch,
                                 replace(source.window.epoch, tap_id=OUTPUT, channel_ids=STEREO.labels))
                self.assertEqual(result.predicted.interval, (ORIGIN, ORIGIN + 1))
                self.assertEqual(result.comparison.status, "unobserved")
                for row, amplitude in zip(result.predictions, pair):
                    self.assertEqual(row.observed_input_peak_bound, amplitude)
                    self.assertEqual(row.rendered.sample_headroom, 1 - amplitude)
                    self.assertEqual(row.rendered.over_ceiling_samples, 0)

    def test_equal_channel_count_requires_matching_layout_and_tap(self):
        self.assertEqual(BACK.labels, ("FL", "FR", "FC", "LFE", "BL", "BR"))
        unassigned = from_wave_mask(0, 6, allow_unassigned=True)
        self.assertEqual(unassigned.labels, tuple(f"CH{i}" for i in range(6)))
        planes = tuple((i,) for i in range(6))
        permuted = ChannelLayout(tuple(reversed(SIDE.labels)))
        for layout in (BACK, unassigned, permuted):
            with self.subTest(layout=layout), self.assertRaisesRegex(ValueError, "ordered source layout"):
                analyze_surround(capture(layout, planes), ROUTE)
        with self.assertRaisesRegex(ValueError, "layout must match"):
            LabeledCapture(SIDE, capture(BACK, planes).window)
        with self.assertRaisesRegex(ValueError, "source layout and tap"):
            analyze_surround(capture(SIDE, planes, tap="another bus"), ROUTE)

    def test_explicit_permutation_restores_side_labels_before_downmix(self):
        permuted = ChannelLayout(tuple(reversed(SIDE.labels)))
        route = SurroundRoute(reorder_matrix(permuted, SIDE), "container", SOURCE)
        original = tuple(reversed(unit_source("SL").window.planes))
        ordered = analyze_surround(capture(permuted, original, tap="container"), route).predicted
        result = analyze_surround(ordered, ROUTE)
        self.assertEqual(rendered_basis(result), (.5, 0))

    def test_subwoofer_feed_keeps_main_and_lfe_paths_separate(self):
        for gain in (1, 2):
            matrix = ChannelMatrix(SIDE, SUB, ((F(1, 2), F(1, 2), 0, gain, 0, 0),),
                                   "admitted passband", allow_drop=True, allow_possible_peak_gain=True)
            route = SurroundRoute(matrix, SOURCE, "subwoofer feed")
            with self.subTest(lfe_gain=gain):
                main = analyze_surround(unit_source("FL"), route)
                lfe = analyze_surround(unit_source("LFE"), route)
                self.assertEqual(rendered_basis(main), (.5,))
                self.assertEqual(rendered_basis(lfe), (gain,))
                self.assertEqual(lfe.predicted.layout.labels, ("CH0",))
                self.assertEqual(lfe.predicted.window.epoch.tap_id, "subwoofer feed")
                self.assertNotIn("LFE", lfe.dropped_source_labels)

    def test_layout_drops_silent_rows_and_rounding_remain_distinct(self):
        matrices = ((0, 0),), ((F(1, 2**1200), 0),)
        captured = capture(STEREO, ((1,), (0,)))
        for rows in matrices:
            with self.subTest(coefficient=rows[0][0]):
                matrix = ChannelMatrix(STEREO, MONO, rows, "explicit mono route", allow_drop=True,
                                       allow_silent_outputs=True)
                result = analyze_surround(captured, SurroundRoute(matrix, SOURCE, "mono bus"))
                self.assertEqual(rendered_basis(result), (0,))
                self.assertEqual(result.predictions[0].analytic_mean_square, rows[0][0]**2)
                if rows[0][0] == 0:
                    self.assertEqual(result.dropped_source_labels, ("FL", "FR"))
                    self.assertEqual(result.silent_target_labels, ("FC",))
                else:
                    self.assertEqual(result.dropped_source_labels, ("FR",))
                    self.assertEqual(result.silent_target_labels, ())


class PowerAndPeakTests(unittest.TestCase):
    def test_coherent_and_orthogonal_frames_have_same_peak_but_different_power(self):
        coherent = ((1, -1),) * 6
        walsh = tuple(tuple((-1)**((n & (j + 1)).bit_count()) for n in range(8)) for j in range(6))
        for planes, expected_power, moments in (
            (coherent, 4, ((1,) * 6,) * 6),
            (walsh, F(3, 2), tuple(tuple(int(i == j) for i in range(6)) for j in range(6))),
        ):
            with self.subTest(expected_power=expected_power):
                result = analyze_surround(capture(SIDE, planes), ROUTE)
                self.assertEqual(result.source_second_moments, moments)
                self.assertEqual(tuple(channel.mean for channel in result.source_levels), (0,) * 6)
                for output in result.predictions:
                    self.assertEqual(output.unit_input_peak_bound, 2)
                    self.assertEqual(output.observed_input_peak_bound, 2)
                    self.assertEqual(output.rendered.levels.signed_peak, 2)
                    self.assertEqual(output.rendered.levels.peak_sample, ORIGIN)
                    self.assertEqual(output.rendered.sample_headroom, -1)
                    self.assertEqual(output.rendered.levels.mean_square, expected_power)
                    self.assertEqual(output.analytic_mean_square, expected_power)
                    self.assertEqual(output.rendered_minus_analytic_mean_square, 0)
        result = analyze_surround(capture(SIDE, coherent), ROUTE)
        self.assertEqual(tuple(row.rendered.over_ceiling_samples for row in result.predictions), (2, 2))

    def test_constant_center_preserves_dc_power(self):
        result = analyze_surround(unit_source("FC"), ROUTE)
        for output in result.predictions:
            self.assertEqual(output.rendered.levels.mean, F(1, 2))
            self.assertEqual(output.rendered.levels.mean_square, F(1, 4))
            self.assertEqual(output.analytic_mean_square, F(1, 4))

    def test_negative_cross_term_can_cancel_a_mono_fold(self):
        bed = capture(SIDE, ((1, -1), (-1, 1), (0, 0), (0, 0), (0, 0), (0, 0)))
        stereo = analyze_surround(bed, ROUTE).predicted
        matrix = ChannelMatrix(STEREO, MONO, ((F(1, 2), F(1, 2)),), "arithmetic mono")
        folded = analyze_surround(stereo, SurroundRoute(matrix, OUTPUT, "mono bus"))
        self.assertEqual(folded.source_second_moments, ((1, -1), (-1, 1)))
        prediction, = folded.predictions
        self.assertEqual(prediction.analytic_mean_square, 0)
        self.assertEqual(prediction.rendered.levels.sample_peak, 0)
        self.assertEqual(prediction.observed_input_peak_bound, 1)
        self.assertEqual(folded.dropped_source_labels, ())
        self.assertEqual(folded.silent_target_labels, ())

    def test_signed_weights_use_absolute_peaks_and_first_sample_ties(self):
        matrix = ChannelMatrix(STEREO, MONO, ((1, -1),), "difference", allow_possible_peak_gain=True)
        route = SurroundRoute(matrix, SOURCE, "difference bus", F(3, 4))
        result = analyze_surround(capture(STEREO, ((-.5, .5), (.25, -.25))), route)
        output, = result.predictions
        self.assertEqual(output.unit_input_peak_bound, 2)
        self.assertEqual(output.observed_input_peak_bound, F(3, 4))
        self.assertEqual(output.rendered.levels.signed_peak, -F(3, 4))
        self.assertEqual(output.rendered.levels.peak_sample, ORIGIN)
        self.assertEqual(output.rendered.sample_headroom, 0)
        self.assertEqual(output.rendered.over_ceiling_samples, 0)

    def test_declared_coefficient_and_rendered_power_are_both_retained(self):
        matrix = ChannelMatrix(MONO, MONO, ((F(1, 3),),), "simple attenuation")
        route = SurroundRoute(matrix, SOURCE, "attenuated bus")
        result = analyze_surround(capture(MONO, ((1, -1),)), route)
        row, = result.predictions
        delivered_power = F(float(F(1, 3)))**2
        self.assertEqual(row.analytic_mean_square, F(1, 9))
        self.assertEqual(row.rendered.levels.mean_square, delivered_power)
        self.assertEqual(row.rendered_minus_analytic_mean_square, delivered_power - F(1, 9))
        self.assertNotEqual(row.rendered_minus_analytic_mean_square, 0)

    def test_exact_ceiling_is_used_for_real_over_limit_counts(self):
        ceiling = 1 - F(1, 2**80)
        route = SurroundRoute(identity_matrix(MONO), SOURCE, OUTPUT, ceiling)
        result = analyze_surround(capture(MONO, ((1,),)), route)
        output, = result.predictions
        self.assertEqual(output.rendered.levels.sample_peak, 1)
        self.assertEqual(output.rendered.over_ceiling_samples, 1)
        self.assertEqual(output.rendered.sample_headroom, -F(1, 2**80))


class ComparisonTests(unittest.TestCase):
    def test_same_basis_signed_residual_retains_channel_labels(self):
        measured = capture(STEREO, ((.625,), (.375,)), tap=OUTPUT)
        result = analyze_surround(unit_source("FC"), ROUTE, observed=measured)
        report = result.comparison
        self.assertEqual(report.status, "compared")
        self.assertEqual(report.interval, (ORIGIN, ORIGIN + 1))
        expected = (("FL", F(1, 8)), ("FR", -F(1, 8)))
        for channel, (label, signed) in zip(report.channels, expected):
            self.assertEqual(channel.observed.levels.label, label)
            self.assertEqual(channel.residual_samples, (signed,))
            self.assertEqual(channel.residual_levels.signed_peak, signed)
            self.assertEqual(channel.residual_levels.mean_square, F(1, 64))

    def test_overlap_levels_and_residuals_use_same_absolute_frames(self):
        route = SurroundRoute(identity_matrix(STEREO), SOURCE, OUTPUT)
        source = capture(STEREO, ((9, .25, -.5, 1), (0, 0, .5, -1)))
        observed = capture(STEREO, ((.375, .75, -1, 8), (0, .25, -1, 9)),
                           tap=OUTPUT, start=ORIGIN + 1)
        result = analyze_surround(source, route, observed=observed)
        self.assertEqual(result.predictions[0].rendered.levels.sample_peak, 9)
        self.assertEqual(result.comparison.interval, (ORIGIN + 1, ORIGIN + 4))
        left, right = result.comparison.channels
        self.assertEqual(left.predicted.levels.interval, result.comparison.interval)
        self.assertEqual(left.observed.levels.interval, result.comparison.interval)
        self.assertEqual(left.predicted.levels.sample_peak, 1)
        self.assertEqual(left.observed.levels.sample_peak, 1)
        self.assertEqual(left.residual_samples, (F(1, 8), F(5, 4), -2))
        self.assertEqual(right.residual_samples, (0, -F(1, 4), 0))
        self.assertEqual(left.residual_levels.peak_sample, ORIGIN + 3)
        self.assertEqual(left.residual_levels.signed_peak, -2)

    def test_missing_overlap_and_observed_zero_are_distinct(self):
        source = unit_source("LFE")
        unobserved = analyze_surround(source, ROUTE)
        self.assertEqual(unobserved.comparison.status, "unobserved")
        observed = capture(STEREO, ((0,), (0,)), tap=OUTPUT, start=ORIGIN + 1)
        result = analyze_surround(source, ROUTE, observed=observed)
        self.assertEqual(result.comparison.status, "no_overlap")
        self.assertEqual(result.comparison.channels, ())
        simultaneous = capture(STEREO, ((0,), (0,)), tap=OUTPUT)
        result = analyze_surround(source, ROUTE, observed=simultaneous)
        self.assertEqual(result.comparison.status, "compared")
        self.assertEqual(tuple(row.residual_samples for row in result.comparison.channels), ((0,), (0,)))

    def test_output_layout_tap_and_unmapped_clock_are_rejected(self):
        source = unit_source("FC")
        for edit in ({"rate_hz": F(44_100)}, {"clock_domain": "other clock"}, {"epoch_id": "other epoch"},
                     {"origin_sample": ORIGIN - 1}, {"units": "Pa"}):
            with self.subTest(edit=edit), self.assertRaisesRegex(ValueError, "observed output"):
                analyze_surround(source, ROUTE, observed=capture(STEREO, ((.5,), (.5,)), tap=OUTPUT, **edit))
        for layout, tap in ((ChannelLayout(("FR", "FL")), OUTPUT), (STEREO, "device feed")):
            with self.subTest(layout=layout, tap=tap), self.assertRaisesRegex(ValueError, "observed output"):
                analyze_surround(source, ROUTE, observed=capture(layout, ((.5,), (.5,)), tap=tap))

    def test_residual_power_is_finite_as_an_exact_value_at_extreme_amplitudes(self):
        amplitude = sys.float_info.max
        route = SurroundRoute(identity_matrix(MONO), SOURCE, OUTPUT, amplitude)
        observed = capture(MONO, ((-amplitude,),), tap=OUTPUT)
        result = analyze_surround(capture(MONO, ((amplitude,),)), route, observed=observed)
        row, = result.comparison.channels
        difference = -2 * F(amplitude)
        self.assertEqual(row.residual_samples, (difference,))
        self.assertEqual(row.residual_levels.mean_square, difference**2)
        self.assertEqual(row.observed.over_ceiling_samples, 0)

    def test_declared_ceiling_and_mapper_frame_limit_validate(self):
        for ceiling in (0, -1, float("nan"), True):
            with self.subTest(ceiling=ceiling), self.assertRaisesRegex(ValueError, "ceiling"):
                SurroundRoute(MATRIX, SOURCE, OUTPUT, ceiling)
        route = SurroundRoute(identity_matrix(MONO), SOURCE, OUTPUT)
        with self.assertRaisesRegex(ValueError, "maximum 256 frames"):
            analyze_surround(capture(MONO, ((0,) * 257,)), route)


if __name__ == "__main__":
    unittest.main()
