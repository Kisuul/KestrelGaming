"""Color scale checks for measurement states, phase, and effective sRGB pairs."""

import sys
import unittest
from decimal import Decimal, ROUND_DOWN, localcontext
from fractions import Fraction as F
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
for skill in (
    "audio-color-scale-design", "audio-reference-validation",
    "audio-visualization-integrity", "audio-oscilloscope", "audio-perceptual-quality",
    "audio-codec-artifacts", "audio-dropout-detection", "audio-phase-coherence",
    "audio-channel-mapping", "audio-surround-analysis", "audio-power-spectral-density",
    "audio-rms-crest-factor", "audio-timebase-sync", "audio-spectrogram-waterfall",
):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_color_scale_design import (
    OrderedScale, PhaseScale, ScaleCoordinate, SrgbColor, check_contrast,
    luminance_reversals, relative_luminance,
)
from reference_dropout_detection import FrameInterval
from reference_oscilloscope import ScopeEpoch
from reference_visualization_integrity import DensityCell, FrequencySpan, project_density_band


def gray(code):
    return SrgbColor.from_rgb8(code, code, code)


BLACK, WHITE = gray(0), gray(255)


class OrderedScaleFixtures(unittest.TestCase):
    def test_shared_and_adaptive_dbfs_ranges(self):
        traces = ((-80, -60, -40), (-40, -20, 0))
        shared = OrderedScale(-80, 0, "dBFS", "full-scale power")
        self.assertEqual(shared.range_mode, "fixed")
        for trace, expected in zip(traces, ((0, F(1, 4), F(1, 2)), (F(1, 2), F(3, 4), 1))):
            with self.subTest(trace=trace):
                adaptive = OrderedScale(
                    min(trace), max(trace), shared.unit, shared.reference, range_mode="adaptive",
                )
                self.assertEqual(adaptive.range_mode, "adaptive")
                self.assertEqual(tuple(adaptive.map(x).position for x in trace), (0, F(1, 2), 1))
                self.assertEqual(tuple(shared.map(x).position for x in trace), expected)

    def test_clipping_preserves_the_value_and_status(self):
        scale = OrderedScale(-80, 0, "dBFS", "full-scale power")
        self.assertEqual(tuple(scale.map(x) for x in (-85, -80, 0, 1, None)), (
            ScaleCoordinate(-85, F(0), "below_range"),
            ScaleCoordinate(-80, F(0), "in_range"),
            ScaleCoordinate(0, F(1), "in_range"),
            ScaleCoordinate(1, F(1), "above_range"),
            ScaleCoordinate(None, None, "unavailable"),
        ))

    def test_zero_power_floor_needs_a_declared_log_scale(self):
        log_scale = OrderedScale(-80, 0, "dBFS", "full-scale power", logarithmic_power=True)
        self.assertEqual(log_scale.map_zero_power(), ScaleCoordinate(None, F(0), "zero_power"))
        self.assertEqual(log_scale.map(0), ScaleCoordinate(0, F(1), "in_range"))
        self.assertEqual(log_scale.map(None), ScaleCoordinate(None, None, "unavailable"))
        linear = OrderedScale(0, 1, "V²", "input mean square")
        self.assertEqual(linear.map(0), ScaleCoordinate(0, F(0), "in_range"))
        with self.assertRaisesRegex(ValueError, "logarithmic power scale"):
            linear.map_zero_power()

    def test_symmetric_signed_differences(self):
        scale = OrderedScale(-6, 6, "dB", "matched baseline", center=0)
        self.assertEqual(tuple(scale.map(x).position for x in (-6, 0, 6)), (0, F(1, 2), 1))
        self.assertEqual(scale.map(-3).position + scale.map(3).position, 1)

    def test_asymmetric_center_and_endpoints(self):
        scale = OrderedScale(-6, 18, "dB", "matched baseline", center=0)
        self.assertEqual(tuple(scale.map(x).position for x in (-6, -3, 0, 9, 18)),
                         (0, F(1, 4), F(1, 2), F(3, 4), 1))
        self.assertEqual(scale.map(-7), ScaleCoordinate(-7, F(0), "below_range"))
        self.assertEqual(scale.map(19), ScaleCoordinate(19, F(1), "above_range"))

    def test_preserve_small_changes_at_a_large_offset(self):
        origin = 2**60
        scale = OrderedScale(origin, origin + 1, "counts", "counter origin")
        x = origin + F(1, 10)
        self.assertEqual(float(x), float(origin))
        self.assertEqual(scale.map(x), ScaleCoordinate(x, F(1, 10), "in_range"))

    def test_reject_invalid_bounds_center_and_metadata(self):
        for args, kwargs in (
            ((0, 0, "dB", "baseline"), {}),
            ((1, 0, "dB", "baseline"), {}),
            ((0, float("inf"), "dB", "baseline"), {}),
            ((0, 1, "", "baseline"), {}),
            ((0, 1, "dB", " "), {}),
            ((0, 1, "dB", "baseline"), {"center": 0}),
            ((0, 1, "dB", "baseline"), {"center": 1}),
            ((0, 1, "dB", "baseline"), {"center": float("nan")}),
            ((0, 1, "dB", "baseline"), {"range_mode": "implicit"}),
            ((0, 1, "dB", "baseline"), {"logarithmic_power": 1}),
        ):
            with self.subTest(args=args, kwargs=kwargs), self.assertRaises(ValueError):
                OrderedScale(*args, **kwargs)

    def test_reject_unqualified_nonfinite_values(self):
        scale = OrderedScale(-80, 0, "dBFS", "full-scale power", logarithmic_power=True)
        for value in (float("nan"), float("inf"), float("-inf"), True):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "finite real"):
                scale.map(value)

    def test_log_floor_uses_band_support_and_linear_power(self):
        epoch = ScopeEpoch("color fixture", 0, F(16_000), "sample clock", "input", "V", ("FC",))
        band = FrequencySpan(0, 4)
        scale = OrderedScale(-80, 0, "dB", "1 V²", logarithmic_power=True)
        for density, coverage, power, status, position in (
            (None, 0, None, "unavailable", None),
            (0, 4, 0, "zero_power", F(0)),
            (F(1, 4), 4, 1, "in_range", F(1)),
        ):
            with self.subTest(density=density):
                measured = project_density_band(
                    (DensityCell(band, density),), band, epoch=epoch,
                    channel_id="FC", aperture=FrameInterval(0, 16), power_unit="V²",
                )
                self.assertEqual(measured.covered_width_hz, coverage)
                self.assertEqual(measured.covered_power, power)
                if measured.covered_power == 0:
                    result = scale.map_zero_power()
                else:
                    result = scale.map(measured.level_db(1, reference_unit="V²", statistic="covered_power"))
                self.assertEqual((result.status, result.position), (status, position))


class PhaseFixtures(unittest.TestCase):
    def test_equivalent_angles_at_the_seam(self):
        for direction in (1, -1):
            scale = PhaseScale(-180, 360, "degrees", direction=direction)
            for angle in (-540, -180, 180, 540, -180 + (2**60 * 360)):
                with self.subTest(direction=direction, angle=angle):
                    self.assertEqual(scale.map(angle), ScaleCoordinate(angle, F(0), "in_range"))

    def test_seam_neighbors_and_orientation(self):
        forward = (F(1, 360), F(359, 360))
        for direction, expected in ((1, forward), (-1, forward[::-1])):
            scale = PhaseScale(-180, 360, "degrees", direction=direction)
            for pair in ((-179, 179), (181, -181)):
                with self.subTest(direction=direction, pair=pair):
                    self.assertEqual(tuple(scale.map(x).position for x in pair), expected)

    def test_fractional_phase_and_missing_phase(self):
        scale = PhaseScale(F(-1, 2), 1, "turns")
        self.assertEqual(scale.map(F(-1, 4)), ScaleCoordinate(F(-1, 4), F(1, 4), "in_range"))
        self.assertEqual(scale.map(None), ScaleCoordinate(None, None, "unavailable"))

    def test_reject_undefined_period_direction_and_value(self):
        for period in (0, -360, float("inf")):
            with self.subTest(period=period), self.assertRaises(ValueError):
                PhaseScale(0, period, "degrees")
        for direction in (0, 2, True):
            with self.subTest(direction=direction), self.assertRaises(ValueError):
                PhaseScale(0, 360, "degrees", direction=direction)
        with self.assertRaises(ValueError):
            PhaseScale(float("nan"), 360, "degrees")
        scale = PhaseScale(0, 360, "degrees")
        for angle in (float("inf"), float("nan"), False):
            with self.subTest(angle=angle), self.assertRaises(ValueError):
                scale.map(angle)


class SrgbFixtures(unittest.TestCase):
    def test_contrast_extremes_and_inclusive_threshold(self):
        pairs = ((BLACK, WHITE, 21), (WHITE, BLACK, 21), (BLACK, BLACK, 1))
        for foreground, background, expected in pairs:
            with self.subTest(foreground=foreground, background=background):
                check = check_contrast(foreground, background, expected)
                self.assertEqual(check.ratio, expected)
                self.assertTrue(check.passed)

    def test_relative_luminance_uses_linear_rgb_weights(self):
        for rgb, expected in (((255, 0, 0), "0.2126"), ((0, 255, 0), "0.7152"), ((0, 0, 255), "0.0722")):
            with self.subTest(rgb=rgb):
                self.assertEqual(relative_luminance(SrgbColor.from_rgb8(*rgb)), Decimal(expected))

    def test_srgb_transfer_at_and_around_the_break(self):
        for code, expected in (
            (F(10, 255), "0.003035269835488374917"),
            (F("0.04045"), "0.003130804953560371517"),
            (F(11, 255), "0.003346535763899158500"),
        ):
            with self.subTest(code=code):
                actual = relative_luminance(SrgbColor((code, code, code)))
                self.assertLess(abs(actual - Decimal(expected)), Decimal("1e-21"))

    def test_contrast_on_both_sides_of_each_threshold(self):
        for code, background, minimum, ratio, passed in (
            (0x77, WHITE, F(9, 2), "4.478089454", False),
            (0x76, WHITE, F(9, 2), "4.542224960", True),
            (0x95, WHITE, 3, "2.995346136", False),
            (0x94, WHITE, 3, "3.033469826", True),
            (0x74, BLACK, F(9, 2), "4.492948073", False),
            (0x75, BLACK, F(9, 2), "4.557768320", True),
            (0x59, BLACK, 3, "2.997974565", False),
            (0x5A, BLACK, 3, "3.044834662", True),
        ):
            with self.subTest(code=code, background=background, minimum=minimum):
                check = check_contrast(gray(code), background, minimum)
                self.assertLess(abs(check.ratio - Decimal(ratio)), Decimal("5e-10"))
                self.assertEqual(check.passed, passed)

    def test_rounding_for_display_cannot_make_a_failure_pass(self):
        for code, background in ((0x95, WHITE), (0x59, BLACK)):
            with self.subTest(code=code, background=background):
                check = check_contrast(gray(code), background, 3)
                self.assertEqual(format(check.ratio, ".2f"), "3.00")
                self.assertFalse(check.passed)

    def test_composited_pair_uses_the_effective_color(self):
        code = round(F(2, 5) * 0x76 + F(3, 5) * 255)
        self.assertEqual(code, 0xC8)
        self.assertTrue(check_contrast(gray(0x76), WHITE, F(9, 2)).passed)
        composed = check_contrast(gray(code), WHITE, F(9, 2))
        self.assertLess(abs(composed.ratio - Decimal("1.673092296")), Decimal("5e-10"))
        self.assertFalse(composed.passed)

    def test_fixed_precision_is_independent_of_the_callers_context(self):
        expected = check_contrast(gray(0x76), WHITE, F(9, 2))
        with localcontext() as context:
            context.prec = 2
            context.rounding = ROUND_DOWN
            self.assertEqual(check_contrast(gray(0x76), WHITE, F(9, 2)), expected)
            self.assertTrue(expected.passed)

    def test_report_quantized_luminance_reversal_in_either_direction(self):
        strip = tuple(gray(code) for code in (0, 0x40, 0x80, 0x7F, 255))
        self.assertEqual(luminance_reversals(strip), ((2, 3),))
        self.assertEqual(luminance_reversals(strip[::-1], direction=-1), ((1, 2),))

    def test_equal_luminance_is_not_a_reversal(self):
        strip = (BLACK, gray(0x40), gray(0x40), WHITE)
        self.assertEqual(luminance_reversals(strip), ())

    def test_reject_invalid_srgb_colors_and_thresholds(self):
        for channels in ((0, 0), (0, 0, 0, 1), (-1, 0, 0), (0, 1.01, 0), (False, 0, 0)):
            with self.subTest(channels=channels), self.assertRaises(ValueError):
                SrgbColor(channels)
        for rgb in ((0, 256, 0), (0, 1.5, 0), (True, 0, 0)):
            with self.subTest(rgb=rgb), self.assertRaises(ValueError):
                SrgbColor.from_rgb8(*rgb)
        for minimum in (F(9, 10), float("nan"), True):
            with self.subTest(minimum=minimum), self.assertRaises(ValueError):
                check_contrast(BLACK, WHITE, minimum)
        with self.assertRaisesRegex(ValueError, "opaque sRGB"):
            check_contrast((0, 0, 0), WHITE, 3)
