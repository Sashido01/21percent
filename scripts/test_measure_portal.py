import unittest

from measure_portal import summarize, summarize_records


class MeasurementSummaryTest(unittest.TestCase):
    def test_summary_small_sample(self):
        self.assertEqual(summarize([3, 1, 2, 4, 5]),
                         {"n": 5, "min": 1, "median": 3, "max": 5})

    def test_nearest_rank_p95(self):
        self.assertEqual(summarize(list(range(1, 21)))["p95"], 19)

    def test_bad_values_and_schema(self):
        for values in ([], [-1], [float("nan")], [float("inf")]):
            with self.assertRaises(ValueError):
                summarize(values)
        with self.assertRaises(ValueError):
            summarize_records([{"a": 1}, {"b": 2}])

    def test_aggregate_records(self):
        self.assertEqual(summarize_records([{"a": 1}, {"a": 3}])["a"]["median"], 2)


if __name__ == "__main__":
    unittest.main()
