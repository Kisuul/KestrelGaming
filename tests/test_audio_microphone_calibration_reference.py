"""Microphone calibration scale, applicability, response, drift, and uncertainty."""

from dataclasses import replace
from fractions import Fraction as F
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for skill in (
    "audio-microphone-calibration", "audio-spl-metering", "audio-dropout-detection",
    "audio-oscilloscope", "audio-envelope-dynamics", "audio-filter-design",
    "audio-rms-crest-factor", "audio-timebase-sync",
):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))

from reference_dropout_detection import FrameInterval
from reference_microphone_calibration import (
    Calibration, CalibrationPath, CalibratorReference, ResponseCurve, SoundField, ToneObservation,
    UncertaintyTerm, calibrate_magnitude, calibrate_window, combine_uncertainty, compare_checks,
)
from reference_oscilloscope import CaptureWindow, ScopeEpoch
from reference_spl_metering import SPLStream, Z_WEIGHTING, summarize_spl
from reference_timebase import DiscontinuityError


O = 2**60 + 53
RATE = F(48000)
FREQ = F(1000)
TONE_BAND = (FREQ, FREQ)
MEASURED_BAND = (F(20), F(15000))
PRESSURE = SoundField("pressure")
FREE = SoundField("free_field", F(0))
SIDE = SoundField("free_field", F(90))
EPOCH = ScopeEpoch("acoustic-raw", O, RATE, "capture-clock", "interface-input", "FS", ("L", "R"))
LEFT = CalibrationPath(EPOCH, "L", "mic-left", "input-1", "24-bit PCM, unit peak", 18, "pad and fixed gain")
REF = CalibratorReference("calibrator", "certificate", "half-inch adapter", "bench conditions", FREQ, 94.1, PRESSURE)
TONE = ToneObservation(LEFT, REF, FrameInterval(O, O + 960), .05, "sine_fit", "qualified")
CAL = Calibration("mic-left-check", TONE)


def raw(left, right=None, *, start=O + 960, path=LEFT):
    return CaptureWindow(path.epoch, start, (tuple(left), tuple(left if right is None else right)))


def convert(capture, *, calibration=CAL, path=LEFT, band_hz=TONE_BAND, sound_field=PRESSURE, **options):
    return calibrate_window(calibration, path=path, capture=capture, sound_field=sound_field, band_hz=band_hz,
                            pressure_epoch_id=options.pop("pressure_epoch_id", "pressure-left"), **options)


def curve(**edits):
    original = ResponseCurve("field-transfer", "response-r1", CAL.calibration_id, FREE, "forward_db",
                             ((F(1000), 0.0), (F(4000), 20 * math.log10(2))))
    return replace(original, **edits)


def magnitude(frequency=FREQ, *, calibration=CAL, path=LEFT, sound_field=PRESSURE, rms=.0125, **options):
    return calibrate_magnitude(calibration, path=path, sound_field=sound_field, frequency_hz=frequency,
                               rms_units=rms, measurement_band_hz=options.pop("measurement_band_hz", MEASURED_BAND),
                               **options)


def fit_rms(samples, frequency_hz):
    """Fit the sine and cosine after removing the intercept from all columns."""
    size = len(samples)
    phase = [2 * math.pi * frequency_hz * index / RATE for index in range(size)]
    a = [math.cos(theta) for theta in phase]
    b = [math.sin(theta) for theta in phase]
    a_mean, b_mean, x_mean = (math.fsum(column) / size for column in (a, b, samples))
    a = [value - a_mean for value in a]
    b = [value - b_mean for value in b]
    x = [value - x_mean for value in samples]
    aa, ab, bb, ax, bx = (
        math.fsum(u * v for u, v in zip(first, second))
        for first, second in ((a, a), (a, b), (b, b), (a, x), (b, x))
    )
    denominator = aa * bb - ab**2
    cosine = (ax * bb - bx * ab) / denominator
    sine = (bx * aa - ax * ab) / denominator
    residual = math.fsum((z - cosine * u - sine * v)**2 for z, u, v in zip(x, a, b))
    return math.hypot(cosine, sine) / math.sqrt(2), math.sqrt(residual / size)


class CalibrationTests(unittest.TestCase):
    def test_effective_calibrator_level_and_scale(self):
        self.assertAlmostEqual(CAL.pa_per_unit, 20.27962833098817, places=12)
        self.assertAlmostEqual(CAL.pa_per_unit * TONE.rms_units, 1.013981416549409, places=13)
        self.assertEqual(CAL.supported_band_hz, TONE_BAND)
        nominal = Calibration("nominal", replace(TONE, reference=replace(REF, level_db_spl=94)))
        self.assertAlmostEqual(nominal.pa_per_unit * TONE.rms_units, 1.002374467254545, places=13)
        self.assertNotEqual(nominal.pa_per_unit, CAL.pa_per_unit)

    def test_rms_and_tone_evidence_must_be_usable(self):
        for rms in (None, True, 0., -1., math.inf, math.nan, F(1, 2**1200)):
            with self.subTest(rms=rms), self.assertRaises(ValueError):
                replace(TONE, rms_units=rms)
        with self.assertRaises(ValueError):
            replace(TONE, method="largest_bin")
        with self.assertRaises(ValueError):
            replace(TONE, residual_rms_units=-.01)
        for status in ("unsettled", "overload", "incomplete", "poor_seal", "unknown"):
            with self.subTest(status=status), self.assertRaisesRegex(ValueError, "qualified tone"):
                Calibration("invalid", replace(TONE, quality=status))
        with self.assertRaisesRegex(ValueError, "fixed gain"):
            Calibration("variable", replace(TONE, path=replace(LEFT, gain_controlled=True)))

    def test_reference_identity_frequency_and_range(self):
        for update in ({"certificate_id": ""}, {"coupler_id": None}, {"frequency_hz": F(0)},
                       {"frequency_hz": 1000.0}, {"level_db_spl": math.nan}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                replace(REF, **update)
        with self.assertRaisesRegex(ValueError, "Nyquist"):
            replace(TONE, reference=replace(REF, frequency_hz=RATE / 2))
        with self.assertRaises(ValueError):
            replace(TONE, interval=FrameInterval(O - 1, O + 2))
        with self.assertRaises(ValueError):
            Calibration("extreme", replace(TONE, reference=replace(REF, level_db_spl=10000)))

    def test_band_qualification_requires_evidence_and_valid_bounds(self):
        with self.assertRaisesRegex(ValueError, "evidence"):
            Calibration("unqualified band", TONE, MEASURED_BAND)
        with self.assertRaises(ValueError):
            Calibration("bad band", TONE, (F(20), F(25000)), "trace")
        with self.assertRaises(ValueError):
            Calibration("orphan evidence", TONE, band_evidence_id="trace")
        record = Calibration("broadband", TONE, MEASURED_BAND, "measured flat band")
        result = convert(raw((.0125, -.0125)), calibration=record, band_hz=MEASURED_BAND)
        self.assertEqual(result.band_hz, MEASURED_BAND)

    def test_known_tone_discriminates_dc_and_residual(self):
        phase = [2 * math.pi * 1000 * index / RATE for index in range(960)]
        signal = [.02 + math.sqrt(2) * (.05 * math.cos(p + .37) + .01 * math.cos(3 * p + .73)) for p in phase]
        fitted, residual = fit_rms(signal, FREQ)
        self.assertAlmostEqual(fitted, .05, places=14)
        self.assertAlmostEqual(residual, .01, places=14)
        broadband = math.sqrt(math.fsum((sample - .02)**2 for sample in signal) / len(signal))
        self.assertAlmostEqual(broadband, .050990195135928, places=14)
        observation = replace(TONE, rms_units=fitted, residual_rms_units=residual, quality="unknown")
        with self.assertRaises(ValueError):
            Calibration("pending residual check", observation)

    def test_known_off_bin_tone_fit_and_single_bin_bias(self):
        size, frequency = 989, F(3989, 4)
        tone = [.02 + math.sqrt(2) * .05 * math.cos(2 * math.pi * frequency * i / RATE + .37) for i in range(size)]
        fitted, residue = fit_rms(tone, frequency)
        self.assertAlmostEqual(fitted, .05, places=14)
        self.assertLess(residue, 1e-14)
        wrong_rms, _ = fit_rms(tone, F(21) * RATE / size)
        # The rectangular DFT basis at bin 21 has zero mean and exact quadrature.
        self.assertAlmostEqual(wrong_rms, .03501686722380015, places=14)
        self.assertAlmostEqual(20 * math.log10(fitted / wrong_rms), 3.09385429818837, places=12)
        fitted_record = Calibration("off-bin", replace(TONE, reference=replace(REF, frequency_hz=frequency),
                                                       interval=FrameInterval(O, O + size), rms_units=fitted))
        self.assertAlmostEqual(fitted_record.pa_per_unit, CAL.pa_per_unit, places=12)


class WindowTests(unittest.TestCase):
    def test_one_channel_at_large_origin_keeps_sign_and_clock(self):
        window = raw((-.0125, 0., .0125), (1., -1., .5))
        result = convert(window)
        self.assertEqual(result.capture.start_sample, O + 960)
        self.assertEqual(result.capture.end_sample_exclusive, O + 963)
        self.assertEqual(result.capture.epoch.origin_sample, window.start_sample)
        self.assertEqual(result.capture.epoch.rate_hz, RATE)
        self.assertEqual(result.capture.epoch.clock_domain, EPOCH.clock_domain)
        self.assertEqual(result.capture.epoch.channel_ids, ("L",))
        self.assertEqual(result.capture.epoch.units, "Pa")
        self.assertEqual(result.calibration, CAL)
        self.assertAlmostEqual(result.capture.planes[0][0], -.25349535413735218, places=14)
        self.assertEqual(result.capture.planes[0][1], 0.)
        self.assertAlmostEqual(result.capture.planes[0][2], .25349535413735218, places=14)

    def test_independent_channel_calibrations(self):
        right = replace(LEFT, channel_id="R", microphone_id="mic-right", input_id="input-2")
        right_cal = Calibration("mic-right-check", replace(TONE, path=right, rms_units=.025))
        source = raw((.0125,), (.00625,))
        left_result = convert(source)
        right_result = convert(source, calibration=right_cal, path=right, pressure_epoch_id="pressure-right")
        self.assertEqual(right_result.capture.epoch.channel_ids, ("R",))
        self.assertEqual(right_result.calibration.calibration_id, "mic-right-check")
        self.assertAlmostEqual(left_result.capture.planes[0][0], right_result.capture.planes[0][0], places=14)

    def test_stale_gain_and_other_path_changes_reject(self):
        for edits in ({"gain_db": 24.020599913}, {"processing_id": "different pad"}, {"microphone_id": "other"},
                      {"format_id": "16-bit PCM"}, {"channel_id": "R"}, {"input_id": "input-2"},
                      {"applied_correction_ids": ("pre-equalization",)}):
            with self.subTest(edits=edits), self.assertRaises(ValueError):
                convert(raw((.025,)), path=replace(LEFT, **edits))
        self.assertAlmostEqual(20 * math.log10(.025 * CAL.pa_per_unit / .00002), 88.07940008672, places=10)

    def test_epoch_mismatch_and_double_calibration_reject(self):
        source = raw((.0125,))
        other_epoch = replace(EPOCH, clock_domain="different clock")
        with self.assertRaises(ValueError):
            convert(replace(source, epoch=other_epoch))
        with self.assertRaises(ValueError):
            convert(convert(source).capture)
        with self.assertRaises(ValueError):
            replace(LEFT, epoch=replace(EPOCH, units=" Pa "))
        with self.assertRaises(ValueError):
            convert(source, pressure_epoch_id=EPOCH.epoch_id)

    def test_field_band_origin_and_overload_gate(self):
        source = raw((.0125,))
        for args in ({"sound_field": FREE}, {"band_hz": MEASURED_BAND}, {"overload": True},
                     {"overload": None}, {"pressure_origin_sample": O - 1},
                     {"pressure_origin_sample": source.start_sample + 1}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                convert(source, **args)

    def test_conversion_rejects_overflow_and_lost_nonzero_pressure(self):
        with self.assertRaisesRegex(ValueError, "binary64"):
            convert(raw((sys.float_info.max,)))
        quiet = Calibration("quiet scale", replace(TONE, reference=replace(REF, level_db_spl=74), rms_units=1.0))
        with self.assertRaisesRegex(ValueError, "binary64"):
            convert(raw((math.ulp(0.),)), calibration=quiet)
        self.assertEqual(convert(raw((0.,)), calibration=quiet).capture.planes, ((0.,),))

    def test_partitioned_pressure_feeds_spl_without_moving_support(self):
        start = O + 960
        tone = tuple(.0125 * math.sqrt(2) * math.cos(2 * math.pi * FREQ * i / RATE + .37) for i in range(960))
        windows = [convert(raw(tone[i:i + 240], start=start + i), pressure_origin_sample=start)
                   for i in range(0, len(tone), 240)]
        epoch = windows[0].capture.epoch
        meter = SPLStream(epoch, calibration_id=CAL.calibration_id)
        blocks = [meter.ingest(epoch=w.capture.epoch, start_sample=w.capture.start_sample,
                               pressure_planes=w.capture.planes) for w in windows]
        span = FrameInterval(start, start + len(tone))
        summary = summarize_spl(blocks, epoch=epoch, calibration_id=CAL.calibration_id, weighting=Z_WEIGHTING,
                                channel_id="L", requested=span)
        self.assertEqual(summary.observed_frames, 960)
        self.assertEqual(summary.missing, ())
        self.assertEqual(summary.calibration_id, CAL.calibration_id)
        self.assertAlmostEqual(summary.interval_leq_db, 82.05880017344075, places=12)

    def test_gap_stays_missing_after_pressure_conversion(self):
        start = O + 960
        first = convert(raw((.0125,) * 2, start=start))
        later = convert(raw((.0125,) * 2, start=start + 6), pressure_epoch_id="pressure-after-gap")
        meter = SPLStream(first.capture.epoch, calibration_id=CAL.calibration_id)
        a = meter.ingest(epoch=first.capture.epoch, start_sample=start, pressure_planes=first.capture.planes)
        with self.assertRaises(DiscontinuityError):
            meter.ingest(epoch=first.capture.epoch, start_sample=later.capture.start_sample,
                         pressure_planes=later.capture.planes)
        meter.reset_epoch(later.capture.epoch)
        b = meter.ingest(epoch=later.capture.epoch, start_sample=start + 6, pressure_planes=later.capture.planes)
        span = FrameInterval(start, start + 8)
        summary = summarize_spl((a, b), epoch=first.capture.epoch, calibration_id=CAL.calibration_id,
                                weighting=Z_WEIGHTING, channel_id="L", requested=span)
        self.assertEqual(summary.missing, (FrameInterval(start + 2, start + 6),))
        self.assertEqual(summary.observed_frames, 4)
        self.assertIsNone(summary.interval_leq_db)
        self.assertAlmostEqual(summary.observed_leq_db, 82.05880017344075, places=12)


class DriftTests(unittest.TestCase):
    def test_before_after_sign_and_limit(self):
        after = replace(TONE, rms_units=.049, interval=FrameInterval(O + 4800, O + 5760))
        drift = compare_checks(TONE, after, limit_db=.15)
        self.assertAlmostEqual(drift.sensitivity_change_db, -.1754784861501, places=13)
        self.assertAlmostEqual(drift.scale_change_db, .1754784861501, places=13)
        self.assertFalse(drift.within_limit)
        self.assertTrue(compare_checks(TONE, after, limit_db=.20).within_limit)
        self.assertEqual((drift.before, drift.after), (TONE.interval, after.interval))

    def test_reference_change_is_accounted_for_in_the_ratio(self):
        after = replace(TONE, rms_units=.05 * 10**(-.1 / 20), reference=replace(REF, level_db_spl=94),
                        interval=FrameInterval(O + 4800, O + 5760))
        check = compare_checks(TONE, after, limit_db=.001)
        self.assertAlmostEqual(check.sensitivity_change_db, 0., places=13)
        self.assertTrue(check.within_limit)

    def test_incompatible_or_overlapping_checks_reject(self):
        after = replace(TONE, interval=FrameInterval(O + 960, O + 1920))
        for invalid in (TONE, replace(after, path=replace(LEFT, gain_db=17)),
                        replace(after, reference=replace(REF, coupler_id="changed")),
                        replace(after, quality="poor_seal")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                compare_checks(TONE, invalid, limit_db=0.)
        with self.assertRaises(ValueError):
            compare_checks(TONE, after, limit_db=-.1)
        self.assertTrue(compare_checks(TONE, after, limit_db=0.).within_limit)


class ResponseTests(unittest.TestCase):
    def test_anchor_only_scalar_and_silence(self):
        self.assertAlmostEqual(magnitude().pressure_rms_pa, .25349535413735218, places=14)
        self.assertEqual(magnitude(rms=0.).pressure_rms_pa, 0.)
        self.assertIsNone(magnitude(F(2000)))
        self.assertIsNone(magnitude(sound_field=FREE))

    def test_log_interpolation_and_sign_agree_at_endpoints(self):
        forward = curve()
        inverse = curve(convention="inverse_db", points=tuple((f, -g) for f, g in forward.points))
        for frequency, factor in ((F(1000), 1.), (F(2000), 1 / math.sqrt(2)), (F(4000), .5)):
            with self.subTest(frequency=frequency):
                a = magnitude(frequency, sound_field=FREE, response=forward)
                b = magnitude(frequency, sound_field=FREE, response=inverse)
                self.assertAlmostEqual(a.pressure_rms_pa, .25349535413735218 * factor, places=14)
                self.assertEqual(a.pressure_rms_pa, b.pressure_rms_pa)
                self.assertEqual(a.response.revision, "response-r1")

    def test_nonzero_coupler_to_field_offset_persists_at_anchor(self):
        record = Calibration("nominal coupler", replace(TONE, reference=replace(REF, level_db_spl=94)))
        transfer = curve(calibration_id=record.calibration_id, points=((FREQ, .15), (F(4000), .15)))
        result = magnitude(calibration=record, sound_field=FREE, response=transfer, rms=.05)
        self.assertAlmostEqual(result.pressure_rms_pa, .98521268669915442, places=13)

    def test_identified_correction_already_at_reference_or_tap_is_rejected(self):
        ids = ("field-transfer",)
        for on_tap in (False, True):
            with self.subTest(on_tap=on_tap):
                path = replace(LEFT, applied_correction_ids=ids if on_tap else ())
                reference = replace(REF, applied_correction_ids=() if on_tap else ids, sound_field=FREE)
                record = Calibration("already corrected", replace(TONE, path=path, reference=reference))
                response = curve(calibration_id=record.calibration_id, revision="different file revision")
                with self.assertRaisesRegex(ValueError, "already applied"):
                    magnitude(calibration=record, path=path, sound_field=FREE, response=response)
        with self.assertRaises(ValueError):
            Calibration("contradiction", replace(TONE, path=replace(LEFT, applied_correction_ids=ids),
                                                 reference=replace(REF, applied_correction_ids=ids)))

    def test_wrong_incidence_curve_outside_capture_band_and_wrong_anchor(self):
        response = curve()
        self.assertIsNone(magnitude(F(2000), sound_field=SIDE, response=response))
        self.assertIsNone(magnitude(F(5000), sound_field=FREE, response=response))
        self.assertIsNone(magnitude(F(4000), sound_field=FREE, response=response, measurement_band_hz=(F(20), F(3500))))
        with self.assertRaisesRegex(ValueError, "anchor"):
            magnitude(F(2000), sound_field=FREE, response=curve(calibration_id="other"))

    def test_curve_validation(self):
        for points in (((F(1000), 0),), ((F(1000), 0), (F(1000), 1)),
                       ((F(3000), 0), (F(1000), 1)), ((F(0), 0), (F(1000), 1)),
                       ((F(1000), 0), (F(4000), math.inf))):
            with self.subTest(points=points), self.assertRaises(ValueError):
                curve(points=points)
        with self.assertRaises(ValueError):
            SoundField("free_field")
        with self.assertRaises(ValueError):
            SoundField("diffuse_field", F(90))
        with self.assertRaises(ValueError):
            magnitude(rms=-.01)

    def test_nearby_exact_frequency_knots_interpolate(self):
        lower = F(1000)
        upper = lower + F(1, 2**1200)
        response = curve(points=((lower, 0), (upper, 6)))
        self.assertEqual(response.correction_db(lower), 0.)
        self.assertEqual(response.correction_db((lower + upper) / 2), -3.)
        self.assertEqual(response.correction_db(upper), -6.)


    def test_subnormal_log_spans_preserve_interior_corrections(self):
        lower = F(1000)
        for exponent in range(1070, 1075):
            gap = lower / 2**exponent
            points = ((lower, 0), (lower + gap, 6))
            for convention, sign in (("forward_db", -1), ("inverse_db", 1)):
                response = curve(points=points, convention=convention)
                for part in (F(1, 4), F(1, 2), F(3, 4)):
                    with self.subTest(exponent=exponent, convention=convention, part=part):
                        expected = sign * float(6 * part)
                        self.assertEqual(response.correction_db(lower + gap * part), expected)

    def test_small_distance_to_either_knot_survives_the_gain_blend(self):
        lower, upper = F(1000), F(2000)
        tiny_gap = F(1, 2**1080)
        large_gain = 2.0**1000
        expected = -2.0**-80 / math.log(2)
        for query, gains in ((lower * (1 + tiny_gap), (0, large_gain)),
                             (upper / (1 + tiny_gap), (large_gain, 0))):
            with self.subTest(gains=gains):
                response = curve(points=((lower, gains[0]), (upper, gains[1])))
                self.assertTrue(math.isclose(response.correction_db(query), expected, rel_tol=4e-15))


class UncertaintyTests(unittest.TestCase):
    def test_independent_and_expanded_budget(self):
        terms = (UncertaintyTerm("certificate", .20), UncertaintyTerm("repeat", .10), UncertaintyTerm("gain", .15))
        result = combine_uncertainty(terms, coverage_factor=2, coverage_basis="fixture coverage factor")
        self.assertAlmostEqual(result.standard_db, .2692582403567252, places=15)
        self.assertAlmostEqual(result.expanded_db, .5385164807134504, places=15)
        self.assertEqual(result.coverage_factor, 2.)
        self.assertEqual(result.terms, terms)

    def test_signed_shared_source_models_point_six_correlation(self):
        def terms(sign):
            return (UncertaintyTerm("shared", .20), UncertaintyTerm("shared", .06, sign),
                    UncertaintyTerm("repeat independent", .08, sign), UncertaintyTerm("gain", .15))

        self.assertAlmostEqual(combine_uncertainty(terms(1)).standard_db, .3106444913401813, places=15)
        self.assertAlmostEqual(combine_uncertainty(terms(-1)).standard_db, .2202271554554524, places=15)

    def test_shared_reference_cancels_in_difference(self):
        inputs = (UncertaintyTerm("reference", F(1, 5), 1), UncertaintyTerm("reference", F(1, 5), -1),
                  UncertaintyTerm("repeat before", .10), UncertaintyTerm("repeat after", .10, -1))
        self.assertAlmostEqual(combine_uncertainty(inputs).standard_db, .1414213562373095, places=15)

    def test_missing_term_and_coverage_metadata(self):
        terms = (UncertaintyTerm("fit", .1), UncertaintyTerm("seal", None))
        result = combine_uncertainty(terms, coverage_factor=2, coverage_basis="declared")
        self.assertIsNone(result.standard_db)
        self.assertIsNone(result.expanded_db)
        with self.assertRaises(ValueError):
            combine_uncertainty(terms, coverage_factor=2)
        with self.assertRaises(ValueError):
            UncertaintyTerm("invalid", -.02)

    def test_source_cancellation_uses_represented_products(self):
        terms = (UncertaintyTerm("shared", 1e308, 2), UncertaintyTerm("shared", 1e308, -2),
                 UncertaintyTerm("independent", .125))
        self.assertEqual(combine_uncertainty(terms).standard_db, .125)


if __name__ == "__main__":
    unittest.main()
