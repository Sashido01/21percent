import json
import tempfile
import unittest
from pathlib import Path

from measure_portal import (summarize, summarize_records, resource_summary, compare_resources,
                            navigation_resource_totals, baseline_provenance)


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


    def test_universe_directory_index_and_resource_totals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "universe").mkdir()
            (root / "universe/index.html").write_bytes(b"fixture")
            rows = [{"path": "/universe/", "transfer": 12, "encoded": 10, "decoded": 20},
                    {"path": "/cached.js", "transfer": 0, "encoded": 5, "decoded": 5}]
            sample = {"resources": rows, "transfer_bytes": 12}
            self.assertEqual(resource_summary([sample], root)["/universe/"]["static_bytes"], 7)
            self.assertEqual(navigation_resource_totals(sample), {
                "encoded_bytes": 15, "decoded_bytes": 25, "timing_entries": 2,
                "entries_with_transfer": 1})
            with self.assertRaisesRegex(ValueError, "reconcile"):
                navigation_resource_totals({**sample, "transfer_bytes": 11})

    def test_baseline_requires_exact_sha(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "baseline.json"
            good = {"integrated_sha": "a" * 40, "tree_sha": "b" * 40}
            file.write_text(json.dumps({"provenance": good}), encoding="utf-8")
            self.assertEqual(baseline_provenance(file), good)
            for bad in ("main", "--help", "", 4):
                file.write_text(json.dumps({"provenance": {**good, "integrated_sha": bad}}),
                                encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Invalid baseline SHA"):
                    baseline_provenance(file)


if __name__ == "__main__":
    unittest.main()
