"""Waveform and spectral display checks with exact support and scale anchors."""

from fractions import Fraction as F
from math import copysign, inf, log10
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in (
    "audio-visualization-integrity", "audio-perceptual-quality", "audio-oscilloscope",
    "audio-dropout-detection", "audio-codec-artifacts", "audio-channel-mapping",
    "audio-surround-analysis", "audio-phase-coherence", "audio-power-spectral-density",
    "audio-rms-crest-factor", "audio-timebase-sync", "audio-spectrogram-waterfall",
):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_dropout_detection import FrameInterval
from reference_oscilloscope import CaptureWindow, ScopeEpoch, project_waveform
from reference_perceptual_quality import CaptureTrack
from reference_stft import stft_frames
from reference_visualization_integrity import (
    DensityCell, FrequencySpan, project_density_band, project_waveform_view,
)


B = 2**60 + 70
RATE = 16_000
EPOCH = ScopeEpoch("fixture", B, F(RATE), "sample clock", "input", "V", ("FC",))
STEREO = ScopeEpoch("stereo", B, F(RATE), "sample clock", "input", "V", ("FL", "FR"))
WAVE = (0, 0, 1, 0, 0, 0, 0, 0, 0, -0.5, 0, 0, 0, 0, 0, 0)
SEGMENTS = ((0, 4), (8, 13), (15, 16))


def span(first, end):
    return FrameInterval(B + first, B + end)


def track(planes=(WAVE,), segments=SEGMENTS, epoch=EPOCH):
    return CaptureTrack(epoch, tuple(
        CaptureWindow(epoch, B + first, tuple(plane[first:end] for plane in planes))
        for first, end in segments
    ))


def offsets(points):
    return tuple(p.sample_index - B for p in points)


def cell(low, high, value):
    return DensityCell(FrequencySpan(low, high), value)


CELLS = (cell(0, 1, 1), cell(1, 4, F(1, 100)))


def spectrum(cells=CELLS, low=0, high=4, *, aperture=None, channel="FC", power_unit="V²"):
    return project_density_band(
        cells, FrequencySpan(low, high), epoch=EPOCH, channel_id=channel,
        aperture=span(0, 4) if aperture is None else aperture, power_unit=power_unit,
    )


class WaveformFixtures(unittest.TestCase):
    def test_four_column_envelope_keeps_extrema_and_subpixel_gap(self):
        view = project_waveform_view(track(), span(0, 16), width=4)
        self.assertEqual(view.mode, "min_max")
        self.assertEqual(tuple(b.support for b in view.buckets), tuple(span(i, i+4) for i in range(0, 16, 4)))
        self.assertEqual(tuple(b.valid_count for b in view.buckets), (4, 0, 4, 2))
        self.assertEqual(tuple(b.status for b in view.buckets), ("complete", "unavailable", "complete", "partial"))
        observed = tuple((b.extrema[0].minimum, b.extrema[0].maximum) if b.extrema else None
                         for b in view.buckets)
        self.assertEqual(observed, ((0, 1), None, (-0.5, 0), (0, 0)))
        self.assertEqual(view.buckets[0].extrema[0].maximum_sample, B + 2)
        self.assertEqual(view.buckets[2].extrema[0].minimum_sample, B + 9)
        tail = view.buckets[3]
        self.assertEqual(tuple(p.support for p in tail.pieces), (span(12, 13), span(15, 16)))
        self.assertEqual(tuple(offsets(p.points_by_channel[0]) for p in tail.pieces), ((12,), (15,)))
        stride = tuple(view.sample_at(B+i) for i in (0, 4, 8, 12))
        self.assertEqual(tuple(p.values[0] if p else None for p in stride), (0, None, 0, 0))

    def test_connected_paths_cross_only_observed_column_boundaries(self):
        view = project_waveform_view(track(), span(0, 16), width=4)
        paths = view.line_runs()
        self.assertEqual(tuple(run.support for run in paths), tuple(span(*pair) for pair in SEGMENTS))
        self.assertEqual(tuple(offsets(run.points_by_channel[0]) for run in paths),
                         ((0, 2, 3), (8, 9, 11, 12), (15,)))
        self.assertEqual(tuple(p.values[0] for p in paths[1].points_by_channel[0]), (0, -0.5, 0, 0))

    def test_uneven_columns_and_cursor_ownership_use_the_same_integer_edges(self):
        for width, edges, counts in (
            (3, (0, 5, 10, 16), (4, 2, 4)), (5, (0, 3, 6, 9, 12, 16), (3, 1, 1, 3, 2)),
        ):
            with self.subTest(width=width):
                view = project_waveform_view(track(), span(0, 16), width=width)
                self.assertEqual(tuple(b.support.start_sample - B for b in view.buckets) + (16,), edges)
                self.assertEqual(tuple(b.valid_count for b in view.buckets), counts)
                for column, (first, stop) in enumerate(zip(edges, edges[1:])):
                    for tick in range(first, stop):
                        self.assertIs(view.bucket_at(B + tick), view.buckets[column])
        self.assertEqual(float(B + 10), float(B + 9))

    def test_point_mode_preserves_all_observed_samples_and_run_bounds(self):
        view = project_waveform_view(track(), span(0, 16), width=17)
        self.assertEqual(view.mode, "points")
        self.assertEqual(view.buckets, ())
        self.assertIsNone(view.bucket_at(B + 2))
        self.assertEqual(tuple(offsets(run.points_by_channel[0]) for run in view.line_runs()),
                         ((0, 1, 2, 3), (8, 9, 10, 11, 12), (15,)))
        self.assertIsNone(view.sample_at(B + 4))
        self.assertEqual(view.sample_at(B + 2).values, (1,))

    def test_one_column_preserves_runs_and_exact_cursor_sample(self):
        view = project_waveform_view(track(), span(0, 16), width=1)
        self.assertEqual(view.buckets[0].valid_count, 10)
        self.assertEqual(tuple(p.support for p in view.line_runs()), tuple(span(*pair) for pair in SEGMENTS))
        projected_ticks = tuple(i for p in view.line_runs() for i in offsets(p.points_by_channel[0]))
        self.assertNotIn(1, projected_ticks)
        self.assertEqual(view.sample_at(B + 1).sample_index, B + 1)
        self.assertEqual(view.sample_at(B + 1).values, (0,))
        self.assertEqual(view.bucket_at(B + 13).status, "partial")
        self.assertIsNone(view.sample_at(B + 13))

    def test_capture_block_boundaries_do_not_break_contiguous_runs(self):
        original = project_waveform_view(track(), span(0, 16), width=3)
        chunked = track(segments=((0, 1), (1, 2), (2, 4), (8, 10), (10, 13), (15, 16)))
        replay = project_waveform_view(chunked, span(0, 16), width=3)
        self.assertEqual(replay.buckets, original.buckets)
        self.assertEqual(replay.line_runs(), original.line_runs())

    def test_each_channel_has_its_own_first_last_and_extrema(self):
        left = (0, 2, 2, 0, -1, -1, 0, -0.0)
        right = (0, 0, -3, -3, 0, 4, 4, 0)
        source = track((left, right), ((0, 8),), STEREO)
        view = project_waveform_view(source, span(0, 8), width=1)
        low, high = view.buckets[0].extrema
        self.assertEqual((low.minimum_sample, low.maximum_sample), (B + 4, B + 1))
        self.assertEqual((high.minimum_sample, high.maximum_sample), (B + 2, B + 5))
        self.assertEqual(tuple(offsets(p) for p in view.line_runs()[0].points_by_channel),
                         ((0, 1, 4, 7), (0, 2, 5, 7)))
        self.assertEqual(view.sample_at(B + 5).values, (-1, 4))
        self.assertEqual(copysign(1, view.sample_at(B + 7).values[0]), -1)
        self.assertEqual(view.track.epoch.channel_ids, ("FL", "FR"))

    def test_viewport_crops_observations_without_moving_timestamps(self):
        for width in (2, 30):
            with self.subTest(width=width):
                view = project_waveform_view(track(), span(3, 12), width=width)
                self.assertEqual(tuple(run.support for run in view.line_runs()), (span(3, 4), span(8, 12)))
                with self.assertRaisesRegex(ValueError, "sample coordinate"):
                    view.sample_at(B + 2)
                with self.assertRaisesRegex(ValueError, "sample coordinate"):
                    view.bucket_at(B + 12)

    def test_empty_target_support_and_observed_zero_remain_distinct(self):
        empty = project_waveform_view(track(segments=()), span(0, 1), width=1)
        self.assertEqual(empty.line_runs(), ())
        self.assertEqual(empty.buckets[0].extrema, ())
        self.assertIsNone(empty.sample_at(B))
        zero = project_waveform_view(track(segments=((0, 1),)), span(0, 1), width=1)
        self.assertEqual(zero.buckets[0].status, "complete")
        self.assertEqual(zero.buckets[0].extrema[0].minimum, 0)
        self.assertEqual(zero.line_runs()[0].support, span(0, 1))

    def test_complete_capture_matches_oscilloscope_buckets(self):
        complete = track(segments=((0, 16),))
        for width in range(1, 17):
            with self.subTest(width=width):
                view = project_waveform_view(complete, span(0, 16), width=width)
                scope = project_waveform(complete.windows[0], width=width)
                self.assertEqual(tuple((b.support.start_sample, b.support.end_sample_exclusive, b.extrema)
                                       for b in view.buckets),
                                 tuple((b.start_sample, b.end_sample_exclusive, b.extrema) for b in scope.buckets))

    def test_reject_invalid_viewport_and_width(self):
        for width in (True, 0, 4.5):
            with self.subTest(width=width), self.assertRaisesRegex(ValueError, "width"):
                project_waveform_view(track(), span(0, 16), width=width)
        with self.assertRaisesRegex(ValueError, "epoch"):
            project_waveform_view(track(), span(-1, 16), width=1)
        with self.assertRaisesRegex(ValueError, "length"):
            project_waveform_view(track(), span(0, 4097), width=1)


class SpectrumFixtures(unittest.TestCase):
    def test_integrate_linear_density_before_logarithm(self):
        result = spectrum()
        self.assertEqual((result.status, result.requested.width_hz, result.covered_width_hz),
                         ("complete", 4, 4))
        self.assertEqual((result.covered_power, result.covered_mean_density), (F(103, 100), F(103, 400)))
        self.assertAlmostEqual(result.level_db(1, reference_unit="V²/Hz", statistic="covered_mean_density"),
                               -5.892227666228, places=11)
        self.assertAlmostEqual(result.level_db(1, reference_unit="V²", statistic="covered_power"),
                               10 * log10(F(103, 100)), places=13)
        wrong = (10 * log10(1) + 3 * (10 * log10(0.01))) / 4
        self.assertEqual(wrong, -15)
        self.assertEqual((result.epoch, result.channel_id, result.aperture, result.cells),
                         (EPOCH, "FC", span(0, 4), CELLS))

    def test_clipped_overlap_uses_hertz_width_and_keeps_cell_identity(self):
        result = spectrum(low=F(1, 2), high=2)
        self.assertEqual(result.overlaps, ((0, FrequencySpan(F(1, 2), 1)), (1, FrequencySpan(1, 2))))
        self.assertEqual((result.covered_width_hz, result.covered_power, result.covered_mean_density),
                         (F(3, 2), F(51, 100), F(17, 50)))

    def test_rebinning_preserves_power_on_disjoint_bands(self):
        lower, upper = spectrum(high=2), spectrum(low=2)
        self.assertEqual((lower.covered_power, upper.covered_power), (F(101, 100), F(1, 50)))
        self.assertEqual(lower.covered_power + upper.covered_power, spectrum().covered_power)

    def test_missing_width_and_valid_zero_have_different_states(self):
        incomplete = (cell(0, 1, 1), cell(1, 3, None), cell(3, 4, F(1, 100)))
        result = spectrum(incomplete)
        self.assertEqual((result.status, result.covered_width_hz, result.requested.width_hz), ("partial", 2, 4))
        self.assertEqual((result.covered_power, result.covered_mean_density), (F(101, 100), F(101, 200)))
        self.assertEqual(tuple(i for i, _ in result.overlaps), (0, 2))
        gap = spectrum(incomplete, 1, 3)
        self.assertEqual((gap.status, gap.covered_width_hz, gap.covered_mean_density), ("unavailable", 0, None))
        self.assertIsNone(gap.level_db(1, reference_unit="V²/Hz", statistic="covered_mean_density"))
        zero = spectrum((cell(1, 3, 0),), 1, 3)
        self.assertEqual((zero.status, zero.covered_width_hz, zero.covered_power), ("complete", 2, 0))
        self.assertEqual(zero.level_db(1, reference_unit="V²/Hz", statistic="covered_mean_density"), -inf)

    def test_one_sided_endpoint_cells_preserve_declared_bin_power(self):
        edges = (0, 1000, 3000, 5000, 7000, 8000)
        powers = (F(1), F(0), F(2), F(0), F(1, 4))
        cells = tuple(cell(lo, hi, power / (hi - lo))
                      for lo, hi, power in zip(edges, edges[1:], powers))
        result = spectrum(cells, 0, 8000)
        self.assertEqual((result.status, result.covered_power), ("complete", F(13, 4)))
        self.assertEqual(spectrum(cells, 7000, 8000).covered_power, F(1, 4))
        self.assertEqual(spectrum(cells, 0, 1000).covered_power, 1)

    def test_validate_units_reference_and_density_support(self):
        result = spectrum()
        with self.assertRaisesRegex(ValueError, "units"):
            result.level_db(1, reference_unit="V²", statistic="covered_mean_density")
        with self.assertRaisesRegex(ValueError, "positive"):
            result.level_db(0, reference_unit="V²", statistic="covered_power")
        with self.assertRaisesRegex(ValueError, "select"):
            result.level_db(1, reference_unit="V²", statistic="display color")
        with self.assertRaisesRegex(ValueError, "Nyquist"):
            spectrum(high=8001)
        with self.assertRaisesRegex(ValueError, "Nyquist"):
            spectrum((cell(7999, 8001, None),))
        for cells in ((cell(0, 3, None), cell(2, 4, 1)), CELLS[::-1]):
            with self.subTest(cells=cells), self.assertRaisesRegex(ValueError, "ordered and disjoint"):
                spectrum(cells)
        with self.assertRaisesRegex(ValueError, "channel"):
            spectrum(channel="FL")
        with self.assertRaisesRegex(ValueError, "aperture"):
            spectrum(aperture=span(-1, 4))
        with self.assertRaisesRegex(ValueError, "power unit"):
            spectrum(power_unit="")
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            cell(0, 1, -1)
        with self.assertRaisesRegex(ValueError, "finite"):
            cell(0, 1, float("nan"))

    def test_display_slots_keep_unavailable_frame_at_its_original_time(self):
        frames = stft_frames([0, 1, 0, 0, 0, 1, 0, 0], [1] * 4, RATE, 2, origin_sample=B)["frames"]
        self.assertEqual(tuple(f["center_sample_twice"] - 2 * B for f in frames), (3, 7, 11))
        records = []
        occupied_source_ticks = set()
        for i, frame in enumerate(frames):
            source = FrameInterval(frame["start_sample"], frame["end_sample_exclusive"])
            slot = span(i*2, i*2+2)
            result = spectrum(() if i == 1 else CELLS, aperture=source)
            records.append((slot, result.status, result.aperture))
            occupied_source_ticks.update(range(source.start_sample, source.end_sample_exclusive))
        self.assertEqual(records, [
            (span(0, 2), "complete", span(0, 4)), (span(2, 4), "unavailable", span(2, 6)),
            (span(4, 6), "complete", span(4, 8)),
        ])
        self.assertEqual(sum(record[2].frames for record in records), 12)
        self.assertEqual(len(occupied_source_ticks), 8)
