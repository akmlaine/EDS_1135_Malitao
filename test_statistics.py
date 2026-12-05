import unittest

import numpy as np
import pandas as pd

from analysis import pipeline


class CorbyStatisticsTests(unittest.TestCase):
    def setUp(self):
        self.source = pd.DataFrame({
            **pipeline.FILTER_FIELDS,
            "id": ["a", "b", "c"],
            "phenomenonTime": ["2001-01-01", "2001-01-02", "2001-01-04"],
            "result": ["20", "14", "14"],
        })
        self.cleaned = pipeline.clean_dataset(self.source)

    def test_reading_and_interval_denominators(self):
        df = pipeline.calculate_cooling_rates(self.cleaned)
        stats = pipeline.calculate_statistics(df)
        temp, rate = stats["result"], stats["rate_C_per_day"]
        self.assertEqual((temp["count"], rate["count"]), (3, 2))
        self.assertEqual((temp["mean"], temp["median"], temp["variance"]), (16, 14, 12))
        self.assertAlmostEqual(temp["standard_deviation"], 12 ** 0.5)
        self.assertAlmostEqual(temp["skewness"], 3 ** 0.5)
        self.assertEqual((rate["mean"], rate["variance"]), (-3, 18))
        self.assertIsNone(rate["skewness"])
        self.assertTrue(pd.isna(df.iloc[0]["change_type"]))
        groups = pipeline.compare_temperature_changes(df)
        self.assertEqual(groups["observations"].sum(), 2)
        self.assertEqual(groups.loc["No Change", "average_temperature"], 14)

    def test_constant_and_insufficient_pairs(self):
        self.cleaned["result"] = 7.0
        df = pipeline.calculate_cooling_rates(self.cleaned)
        self.assertIsNone(pipeline.calculate_statistics(df)["result"]["skewness"])
        matrix = pipeline.calculate_correlation(df)
        self.assertTrue(np.isnan(matrix.loc["result", "interval_days"]))
        counts = pipeline.correlation_sample_sizes(df)
        self.assertEqual(counts.loc["result", "interval_days"], 2)
        df = df.iloc[:2]
        self.assertEqual(pipeline.correlation_sample_sizes(df).loc["result", "interval_days"], 1)
        self.assertIsNone(pipeline.calculate_statistics(df)["interval_days"]["variance"])

    def test_validate_before_pairing(self):
        for field in ("samplingPoint.notation", "unit"):
            with self.subTest(field=field):
                changed = self.cleaned.copy()
                changed.loc[0, field] = "other"
                with self.assertRaisesRegex(ValueError, field):
                    pipeline.calculate_cooling_rates(changed)
        tied = self.cleaned.copy()
        tied.loc[1, "phenomenonTime"] = tied.loc[0, "phenomenonTime"]
        for bad_order in (tied, self.cleaned.iloc[::-1]):
            with self.assertRaisesRegex(ValueError, "positive"):
                pipeline.calculate_cooling_rates(bad_order)

    def test_subset_and_schema_messages(self):
        with self.assertRaisesRegex(ValueError, "Missing required columns.*unit"):
            pipeline.clean_dataset(self.source.drop(columns="unit"))
        with self.assertRaisesRegex(ValueError, "No usable readings"):
            pipeline.clean_dataset(self.source.assign(unit="FAHRENHEIT"))
        with self.assertRaisesRegex(ValueError, "Only one usable reading"):
            pipeline.clean_dataset(self.source.iloc[:1])


if __name__ == "__main__":
    unittest.main()
