import tempfile
import unittest
from pathlib import Path

from measure_portal import summarize, summarize_records, resource_summary, compare_resources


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


class ResourceAttributionTest(unittest.TestCase):
    def entry(self, path, size):
        return {"path": path, "transfer": size, "encoded": size, "decoded": size}

    def test_duplicates_missing_and_static_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "app.js").write_bytes(b"abc")
            rows = [
                {"transfer_bytes": 10, "resources": [self.entry("/app.js", 4), self.entry("/app.js", 6)]},
                {"transfer_bytes": 0, "resources": []},
            ]
            result = resource_summary(rows, root)
            self.assertEqual(result["/app.js"]["transfer"]["median"], 5)
            self.assertEqual(result["/app.js"]["requests"]["median"], 1)
            self.assertEqual(result["/app.js"]["static_bytes"], 3)
            diff = compare_resources(result, {})
            self.assertEqual(diff[0]["delta"], -5)
            self.assertEqual(diff[0]["after_transfer"], 0)

    def test_reject_inconsistent_and_invalid_sizes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for rows in (
                [{"transfer_bytes": 1, "resources": [self.entry("/a", 2)]}],
                [{"transfer_bytes": 0, "resources": [self.entry("/a", -1)]}],
                [{"transfer_bytes": 1, "resources": [self.entry("/a", True)]}],
                [{"transfer_bytes": 1, "resources": [self.entry("https://example.invalid", 1)]}],
            ):
                with self.assertRaises(ValueError):
                    resource_summary(rows, tmp)


if __name__ == "__main__":
    unittest.main()
