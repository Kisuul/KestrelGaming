"""Nominal auditory bandwidth, represented gain, and covered spectral power."""

from fractions import Fraction as F
from math import inf, log10
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in (
    "audio-psychoacoustics", "audio-noise-snr-sinad", "audio-thd-thdn",
    "audio-power-spectral-density", "audio-oscilloscope", "audio-pitch-tracking",
    "audio-spl-metering", "audio-dropout-detection", "audio-envelope-dynamics",
    "audio-filter-design", "audio-rms-crest-factor", "audio-timebase-sync",
):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_levels import level_db
from reference_psychoacoustics import (
    ConstantBand, NoiseSpectrum, PowerGainProfile, TonalTarget, analyze_band_noise, erb_bandwidth_hz,
)
from reference_spl_metering import _pressure_level


FLAT_DENSITY = F(1, 10**8)
UNIT = "squared amplitude units"


def spectrum(bands, rate=8000):
    return NoiseSpectrum("declared PSD", rate, UNIT, tuple(ConstantBand(*row) for row in bands))


def profile(bands, peak=1):
    return PowerGainProfile("declared power response", peak, tuple(ConstantBand(*row) for row in bands))


def rectangle(low, high, gain=1, nyquist=4000):
    rows = [(low, high, gain)]
    if low > 0:
        rows.insert(0, (0, low, 0))
    if high < nyquist:
        rows.append((high, nyquist, 0))
    return profile(rows, gain)


def tone(frequency=1500, power=F(1, 1000), units=UNIT):
    return TonalTarget("target line", frequency, power, units)


class BandwidthTests(unittest.TestCase):
    def test_nominal_widths_and_flat_density(self):
        powers = []
        source = spectrum(((0, 8000, FLAT_DENSITY),), rate=16_000)
        for center, width, expected_power in (
            (250, 51.683270372, 5.168327037e-7),
            (1000, 132.633081489, 1.326330815e-6),
            (4000, 456.432325958, 4.564323260e-6),
        ):
            with self.subTest(center=center):
                nominal = erb_bandwidth_hz(center)
                self.assertAlmostEqual(float(nominal), width, places=8)
                filter_shape = rectangle(center - nominal / 2, center + nominal / 2, nyquist=8000)
                result = analyze_band_noise(source, filter_shape)
                self.assertEqual(result.represented_erb_hz, nominal)
                self.assertAlmostEqual(float(result.filtered_noise.power), expected_power, places=14)
                powers.append(result.filtered_noise.power)
        self.assertAlmostEqual(10 * log10(float(powers[-1] / powers[0])), 9.460264081, places=8)

    def test_width_uses_peak_power_gain_normalization(self):
        source = spectrum(((0, 4000, FLAT_DENSITY),))
        result = analyze_band_noise(source, rectangle(1000, 2000, F(1, 2)))
        self.assertEqual(result.profile.peak_power_gain, F(1, 2))
        self.assertEqual(result.represented_gain_area_hz, 500)
        self.assertEqual(result.represented_erb_hz, 1000)
        self.assertEqual(result.filtered_noise.power, F(1, 200_000))

    def test_above_nyquist_area_stays_visible(self):
        source = spectrum(((0, 4000, FLAT_DENSITY),))
        model = rectangle(3500, 4500)
        result = analyze_band_noise(source, model)
        self.assertEqual(model.declared_gain_area_hz, 1000)
        self.assertEqual(result.represented_erb_hz, 500)
        self.assertEqual(result.gain_area_above_nyquist_hz, 500)
        self.assertEqual(result.filtered_noise.power, F(1, 200_000))
        self.assertEqual(result.missing_gain_intervals_hz, ())

        cropped = analyze_band_noise(source, model, band_hz=(3700, 3900))
        self.assertEqual(cropped.represented_erb_hz, 200)
        self.assertEqual(cropped.gain_area_above_nyquist_hz, 500)

    def test_nominal_approximation_keeps_its_declared_units(self):
        self.assertEqual(erb_bandwidth_hz(0), F("24.7"))
        self.assertEqual(erb_bandwidth_hz(F("9.265")), F("25.7"))
        for bad in (-1, float("inf"), True):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    erb_bandwidth_hz(bad)


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.gain = rectangle(600, 1100, nyquist=2000)
        self.psd = spectrum(((0, 800, FLAT_DENSITY), (800, 2000, 3 * FLAT_DENSITY)), rate=4000)

    def test_partial_overlaps_integrate_density_with_width(self):
        result = analyze_band_noise(self.psd, self.gain)
        self.assertEqual(result.requested_hz, (0, 2000))
        self.assertEqual(tuple(part.interval_hz for part in result.slices),
                         ((0, 600), (600, 800), (800, 1100), (1100, 2000)))
        self.assertEqual(tuple(part.filtered_noise_power for part in result.slices),
                         (0, F("0.000002"), F("0.000009"), 0))
        self.assertEqual(result.broadband_noise.power, F("0.000044"))
        self.assertEqual(result.filtered_noise.power, F("0.000011"))
        self.assertEqual(result.represented_erb_hz, 500)

    def test_gap_at_positive_gain_holds_both_powers(self):
        psd = spectrum(((0, 800, FLAT_DENSITY), (900, 2000, 3 * FLAT_DENSITY)), rate=4000)
        result = analyze_band_noise(psd, self.gain, target=tone(900))
        for measured in (result.filtered_noise, result.broadband_noise):
            self.assertIsNone(measured.power)
            self.assertEqual(measured.missing_intervals_hz, ((800, 900),))
            self.assertEqual(measured.missing_width_hz, 100)
        self.assertEqual(result.filtered_target_power, F(1, 1000))
        self.assertIsNone(result.filtered_snr_db)
        self.assertEqual(result.represented_erb_hz, 500)

    def test_gap_at_zero_gain_holds_broadband_power_only(self):
        psd = spectrum(((0, 800, FLAT_DENSITY), (800, 1100, 3 * FLAT_DENSITY)), rate=4000)
        result = analyze_band_noise(psd, self.gain, target=tone(900))
        self.assertEqual(result.filtered_noise.power, F("0.000011"))
        self.assertEqual(result.filtered_noise.missing_width_hz, 0)
        self.assertIsNone(result.broadband_noise.power)
        self.assertEqual(result.broadband_noise.missing_intervals_hz, ((1100, 2000),))
        self.assertEqual(result.broadband_noise.missing_width_hz, 900)
        self.assertIsNone(result.broadband_snr_db)
        self.assertIsNotNone(result.filtered_snr_db)

    def test_unknown_gain_stays_distinct_from_zero_gain(self):
        response = profile(((0, 500, F(1, 2)), (800, 1000, 1)))
        psd = spectrum(((0, 1000, FLAT_DENSITY),), rate=2000)
        result = analyze_band_noise(psd, response, target=tone(600))
        self.assertEqual(result.missing_gain_intervals_hz, ((500, 800),))
        self.assertEqual(result.represented_gain_area_hz, 450)
        self.assertEqual(result.filtered_noise.missing_intervals_hz, ((500, 800),))
        self.assertIsNone(result.filtered_noise.power)
        self.assertIsNone(result.filtered_target_power)
        self.assertIsNone(result.filtered_snr_db)
        self.assertEqual(result.broadband_noise.power, F("0.00001"))

    def test_known_zero_density_admits_no_noise_at_unknown_gain(self):
        response = profile(((0, 500, F(1, 2)), (800, 1000, 1)))
        psd = spectrum(((0, 500, FLAT_DENSITY), (500, 800, 0), (800, 1000, FLAT_DENSITY)), rate=2000)
        result = analyze_band_noise(psd, response, target=tone(600))
        self.assertEqual(result.missing_gain_intervals_hz, ((500, 800),))
        self.assertEqual(result.filtered_noise.power, F("0.0000045"))
        self.assertIsNone(result.filtered_target_power)
        self.assertIsNone(result.filtered_snr_db)

    def test_no_observed_bands_records_missing_support(self):
        result = analyze_band_noise(spectrum(()), profile(()))
        self.assertEqual(result.missing_gain_intervals_hz, ((0, 4000),))
        self.assertEqual(result.broadband_noise.missing_width_hz, 4000)
        self.assertEqual(result.filtered_noise.missing_width_hz, 4000)
        self.assertEqual(result.represented_gain_area_hz, 0)
        self.assertIsNone(result.filtered_noise.power)
        self.assertIsNone(result.broadband_noise.power)

    def test_fractional_request_and_breakpoints_stay_exact(self):
        response = profile(((0, 2, F(3, 10)), (2, 3, F(3, 4))))
        source = spectrum(((0, 1, 1), (1, 3, 3)), rate=20)
        result = analyze_band_noise(source, response, band_hz=(F(1, 3), F(11, 4)))
        self.assertEqual(result.broadband_noise.power, F(71, 12))
        self.assertEqual(result.filtered_noise.power, F(223, 80))
        self.assertEqual(result.represented_gain_area_hz, F(17, 16))
        self.assertEqual(tuple(part.interval_hz for part in result.slices),
                         ((F(1, 3), 1), (1, 2), (2, F(11, 4))))


class SignalNoiseTests(unittest.TestCase):
    def setUp(self):
        self.ideal = rectangle(1000, 2000)
        self.skirt = profile(((0, 1000, 0), (1000, 2000, 1), (2000, 2500, 0),
                              (2500, 3500, F(1, 4)), (3500, 4000, 0)))
        self.sources = tuple(
            spectrum(((0, 1000, 0), (1000, 2000, near / 1000), (2000, 2500, 0),
                      (2500, 3500, far / 1000), (3500, 4000, 0)))
            for near, far in ((F("0.010"), F("0.010")), (F("0.0001"), F("0.0199")))
        )

    def test_equal_broadband_power_and_twenty_db_in_band_change(self):
        a, b = (analyze_band_noise(source, self.ideal, target=tone()) for source in self.sources)
        self.assertEqual(a.broadband_noise.power, F("0.020"))
        self.assertEqual(b.broadband_noise.power, a.broadband_noise.power)
        self.assertAlmostEqual(a.broadband_snr_db, -13.010299957, places=8)
        self.assertEqual(a.broadband_snr_db, b.broadband_snr_db)
        self.assertAlmostEqual(a.filtered_snr_db, -10)
        self.assertAlmostEqual(b.filtered_snr_db, 10)

    def test_nonzero_remote_gain_passes_remote_energy(self):
        a, b = (analyze_band_noise(source, self.skirt, target=tone()) for source in self.sources)
        self.assertEqual(a.represented_erb_hz, 1250)
        self.assertEqual(a.filtered_noise.power, F("0.0125"))
        self.assertEqual(b.filtered_noise.power, F("0.005075"))
        self.assertAlmostEqual(a.filtered_snr_db, -10.969100130, places=8)
        self.assertAlmostEqual(b.filtered_snr_db, -7.054360466, places=8)

    def test_apply_gain_to_the_target_and_noise(self):
        psd = spectrum(((0, 4000, FLAT_DENSITY),))
        scaled = profile(((0, 4000, F(1, 4)),), peak=F(1, 4))
        result = analyze_band_noise(psd, scaled, target=tone())
        self.assertEqual(result.filtered_target_power, F(1, 4000))
        self.assertEqual(result.filtered_noise.power, result.broadband_noise.power / 4)
        self.assertEqual(result.filtered_snr_db, result.broadband_snr_db)

    def test_target_at_internal_edge_uses_interval_on_the_right(self):
        psd = spectrum(((0, 4000, FLAT_DENSITY),))
        result = analyze_band_noise(psd, self.ideal, target=tone(2000))
        self.assertEqual(result.target_gain, 0)
        self.assertEqual(result.filtered_target_power, 0)
        self.assertEqual(result.filtered_snr_db, -inf)
        with self.assertRaisesRegex(ValueError, "half-open"):
            analyze_band_noise(psd, self.ideal, target=tone(4000))

    def test_preserve_zero_missing_and_infinite_ratios(self):
        silent = spectrum(((0, 4000, 0),))
        silence = analyze_band_noise(silent, self.ideal, target=tone(power=0))
        self.assertEqual(silence.filtered_target_power, 0)
        self.assertEqual(silence.filtered_noise.power, 0)
        self.assertIsNone(silence.filtered_snr_db)
        present = analyze_band_noise(silent, self.ideal, target=tone())
        self.assertEqual(present.filtered_snr_db, inf)
        no_target = analyze_band_noise(silent, self.ideal)
        self.assertIsNone(no_target.filtered_snr_db)
        self.assertIsNone(no_target.broadband_snr_db)

    def test_snr_scale_handles_large_and_tiny_represented_powers(self):
        psd = spectrum(((0, 4000, F(1, 4000 * 10**500)),))
        result = analyze_band_noise(psd, self.ideal, target=tone(power=10**500))
        self.assertEqual(result.broadband_noise.power, F(1, 10**500))
        self.assertAlmostEqual(result.broadband_snr_db, 10_000, places=9)
        self.assertAlmostEqual(result.filtered_snr_db, 10000 + 10 * log10(4), places=9)

    def test_validate_geometry_power_and_provenance(self):
        for operation in (
            lambda: ConstantBand(-1, 0, 1),
            lambda: ConstantBand(1, 1, 1),
            lambda: ConstantBand(0, 1, -1),
            lambda: ConstantBand(0, 1, float("nan")),
            lambda: profile(((0, 1, F(5, 4)),)),
            lambda: profile(((0, 1, 0),), peak=0),
            lambda: profile(((1, 2, 1), (0, 1, 0))),
            lambda: spectrum(((0, 1200, 0), (1000, 2000, 1))),
            lambda: spectrum(((0, 4001, 0),)),
            lambda: spectrum((), rate=0),
            lambda: analyze_band_noise(self.sources[0], self.ideal, band_hz=(1, 4001)),
            lambda: analyze_band_noise(self.sources[0], self.ideal, target=tone(units="Pa squared")),
            lambda: tone(power=-1),
        ):
            with self.subTest(operation=operation):
                with self.assertRaises(ValueError):
                    operation()


class CalibrationTests(unittest.TestCase):
    def test_playback_transfer_changes_pressure_for_the_same_digital_input(self):
        digital = F(1, 10)
        transfer = F(1, 5)
        pressure = digital * transfer
        self.assertEqual(pressure, F("0.02"))
        self.assertEqual(level_db(float(digital), 1), -20)
        self.assertEqual(_pressure_level(pressure**2), 60)
        self.assertAlmostEqual(_pressure_level((2 * pressure)**2), 66.020599913, places=8)


if __name__ == "__main__":
    unittest.main()
