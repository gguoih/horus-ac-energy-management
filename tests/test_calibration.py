"""تست‌های ابزار کالیبراسیون (acsim/calibration.py).

همه مقادیر مورد انتظار دستی محاسبه شده‌اند؛ هیچ داده واقعی یا
شبیه‌سازی‌شده ساختگی در این تست‌ها به‌عنوان نتیجه گزارش نمی‌شود.
"""

import math
import unittest

from acsim.calibration import (
    ashrae_g14_assessment,
    compute_metrics,
    evaluate_calibration,
    pair_by_timestamp,
    pair_by_timestamp_with_quality,
    temporal_split,
)


class TestComputeMetrics(unittest.TestCase):
    def test_perfect_match_zero_errors(self):
        metrics = compute_metrics([20.0, 22.0, 24.5], [20.0, 22.0, 24.5])
        self.assertEqual(metrics["n"], 3)
        self.assertEqual(metrics["mae"], 0.0)
        self.assertEqual(metrics["rmse"], 0.0)
        self.assertEqual(metrics["bias"], 0.0)

    def test_hand_computed_errors(self):
        metrics = compute_metrics([20.0, 22.0, 24.0], [21.0, 22.0, 23.0])
        self.assertAlmostEqual(metrics["mae"], 2.0 / 3.0)
        self.assertAlmostEqual(metrics["rmse"], math.sqrt(2.0 / 3.0))
        self.assertAlmostEqual(metrics["bias"], 0.0)
        self.assertAlmostEqual(metrics["max_abs_error"], 1.0)
        self.assertAlmostEqual(metrics["mean_measured"], 22.0)
        self.assertAlmostEqual(metrics["mean_simulated"], 22.0)

    def test_positive_bias(self):
        metrics = compute_metrics([20.0, 20.0], [21.0, 23.0])
        self.assertAlmostEqual(metrics["bias"], 2.0)
        self.assertAlmostEqual(metrics["mae"], 2.0)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            compute_metrics([], [])

    def test_length_mismatch_raises(self):
        with self.assertRaises(ValueError):
            compute_metrics([20.0], [20.0, 21.0])

    def test_nonfinite_raises(self):
        with self.assertRaises(ValueError):
            compute_metrics([20.0, float("nan")], [20.0, 21.0])
        with self.assertRaises(ValueError):
            compute_metrics([20.0, 21.0], [20.0, float("inf")])


class TestGuideline14(unittest.TestCase):
    def test_nmbe_cvrmse_hand_computed(self):
        metrics = compute_metrics([20.0, 22.0, 24.0], [21.0, 22.0, 23.0])
        self.assertAlmostEqual(metrics["nmbe_pct"], 0.0)
        self.assertAlmostEqual(
            metrics["cvrmse_pct"], math.sqrt(2.0 / 3.0) / 22.0 * 100.0
        )

    def test_positive_bias_nmbe(self):
        metrics = compute_metrics([20.0, 20.0], [21.0, 23.0])
        self.assertAlmostEqual(metrics["nmbe_pct"], 10.0)
        self.assertAlmostEqual(metrics["cvrmse_pct"], math.sqrt(5.0) / 20.0 * 100.0)

    def test_zero_mean_measured_gives_none(self):
        metrics = compute_metrics([0.0, 0.0], [1.0, -1.0])
        self.assertIsNone(metrics["nmbe_pct"])
        self.assertIsNone(metrics["cvrmse_pct"])
        assessment = ashrae_g14_assessment(metrics, "hourly")
        self.assertIsNone(assessment["compliant"])
        self.assertIsNone(assessment["nmbe_within"])

    def test_period_thresholds_differ(self):
        metrics = compute_metrics([20.0, 20.0], [21.0, 23.0])
        hourly = ashrae_g14_assessment(metrics, "hourly")
        monthly = ashrae_g14_assessment(metrics, "monthly")
        self.assertTrue(hourly["nmbe_within"])
        self.assertTrue(hourly["compliant"])
        self.assertFalse(monthly["nmbe_within"])
        self.assertFalse(monthly["compliant"])
        self.assertEqual(monthly["nmbe_limit_pct"], 5.0)
        self.assertEqual(hourly["cvrmse_limit_pct"], 30.0)

    def test_invalid_period_raises(self):
        with self.assertRaises(ValueError):
            ashrae_g14_assessment(compute_metrics([1.0], [1.0]), "weekly")

    def test_evaluate_includes_g14(self):
        result = evaluate_calibration([20.0] * 10, [20.5] * 10)
        self.assertIn("hourly", result["ashrae_g14"])
        self.assertIn("monthly", result["ashrae_g14"])
        self.assertAlmostEqual(result["overall"]["nmbe_pct"], 2.5)

    def test_nmbe_cvrmse_with_predictors_p(self):
        metrics = compute_metrics(
            [20.0, 20.0, 20.0, 20.0], [22.0, 22.0, 20.0, 20.0], n_predictors=1
        )
        self.assertEqual(metrics["n_predictors"], 1)
        self.assertEqual(metrics["n_minus_p"], 3)
        self.assertAlmostEqual(metrics["nmbe_pct"], (4.0 / 3.0) / 20.0 * 100.0)
        self.assertAlmostEqual(
            metrics["cvrmse_pct"], math.sqrt(8.0 / 3.0) / 20.0 * 100.0
        )

    def test_invalid_predictors_raise(self):
        for bad in (-1, 3, 1.5, True):
            with self.assertRaises(ValueError):
                compute_metrics(
                    [20.0, 20.0, 20.0], [21.0, 21.0, 21.0], n_predictors=bad
                )

    def test_evaluate_with_p_and_data_quality(self):
        result = evaluate_calibration([20.0] * 10, [20.5] * 10, n_predictors=1)
        self.assertEqual(result["n_predictors"], 1)
        self.assertAlmostEqual(
            result["overall"]["nmbe_pct"], (5.0 / 9.0) / 20.0 * 100.0
        )
        self.assertEqual(result["data_quality"]["n_common"], 10)
        self.assertEqual(result["data_quality"]["measured_min"], 20.0)

    def test_pair_quality_counts_dropped(self):
        quality = pair_by_timestamp_with_quality(
            [
                {"timestamp": "a", "v": 1.0},
                {"timestamp": "b", "v": 2.0},
                {"timestamp": "c", "v": 3.0},
            ],
            [
                {"timestamp": "b", "v": 2.5},
                {"timestamp": "c", "v": 3.5},
                {"timestamp": "d", "v": 4.5},
            ],
            "v",
            "v",
        )
        self.assertEqual(quality["n_common"], 2)
        self.assertEqual(quality["n_dropped_measured"], 1)
        self.assertEqual(quality["n_dropped_simulated"], 1)


class TestTemporalSplit(unittest.TestCase):
    def test_split_sizes(self):
        train, validation = temporal_split(10, 0.2)
        self.assertEqual(train, list(range(8)))
        self.assertEqual(validation, [8, 9])

    def test_invalid_fraction_raises(self):
        for fraction in (0.0, 1.0, -0.1, 1.5):
            with self.assertRaises(ValueError):
                temporal_split(10, fraction)

    def test_too_few_points_raises(self):
        with self.assertRaises(ValueError):
            temporal_split(1, 0.5)


class TestEvaluateCalibration(unittest.TestCase):
    def test_evidence_labels_and_subsets(self):
        measured = [20.0] * 10
        simulated = [21.0] * 8 + [20.0] * 2
        result = evaluate_calibration(measured, simulated, validation_fraction=0.2)
        self.assertEqual(result["evidence_measured"], "USER_PROVIDED")
        self.assertEqual(result["evidence_simulated"], "SIMULATED")
        self.assertEqual(result["calibration"]["n"], 8)
        self.assertAlmostEqual(result["calibration"]["mae"], 1.0)
        self.assertEqual(result["validation"]["n"], 2)
        self.assertAlmostEqual(result["validation"]["mae"], 0.0)
        self.assertAlmostEqual(result["overall"]["mae"], 0.8)


class TestPairByTimestamp(unittest.TestCase):
    def test_inner_join_sorted(self):
        measured_rows = [
            {"timestamp": "2026-07-01T12:00", "indoor_temp_c": 26.0},
            {"timestamp": "2026-07-01T13:00", "indoor_temp_c": 27.0},
            {"timestamp": "2026-07-01T11:00", "indoor_temp_c": 25.0},
        ]
        simulated_rows = [
            {"timestamp": "2026-07-01T13:00", "indoor_c": 27.5},
            {"timestamp": "2026-07-01T12:00", "indoor_c": 26.5},
            {"timestamp": "2026-07-01T14:00", "indoor_c": 28.0},
        ]
        times, measured, simulated = pair_by_timestamp(
            measured_rows, simulated_rows, "indoor_temp_c", "indoor_c"
        )
        self.assertEqual(times, ["2026-07-01T12:00", "2026-07-01T13:00"])
        self.assertEqual(measured, [26.0, 27.0])
        self.assertEqual(simulated, [26.5, 27.5])

    def test_no_overlap_raises(self):
        with self.assertRaises(ValueError):
            pair_by_timestamp(
                [{"timestamp": "a", "v": 1.0}],
                [{"timestamp": "b", "v": 2.0}],
                "v",
                "v",
            )

    def test_missing_column_raises(self):
        with self.assertRaises(ValueError):
            pair_by_timestamp(
                [{"timestamp": "a"}],
                [{"timestamp": "a", "v": 2.0}],
                "v",
                "v",
            )


if __name__ == "__main__":
    unittest.main()
