import copy
import json
from pathlib import Path
import unittest

from compare_portal_performance import compare, validate

BASELINE = Path(__file__).resolve().parents[1] / "benchmarks/portal-baseline.json"


class ComparePerformanceTest(unittest.TestCase):
    def setUp(self):
        self.base = json.loads(BASELINE.read_text(encoding="utf-8"))["report"]
        self.current = copy.deepcopy(self.base)

    def test_equal_and_zero_denominator(self):
        result = compare(self.base, self.current)
        self.assertEqual(result["status"], "OBSERVED")
        self.assertEqual(len(result["metrics"]), 34)
        zero = next(x for x in result["metrics"] if
                    x["scenario"] == "portal_cache_enabled" and x["metric"] == "transfer_bytes")
        self.assertNotIn("delta_percent", zero)

    def test_disjoint_range_warning(self):
        stat = self.current["scenarios"]["library_search"]["sync_ms"]
        for key in ("min", "median", "max", "p95"):
            stat[key] += 2
        result = compare(self.base, self.current)
        self.assertEqual(result["status"], "REVIEW")
        self.assertEqual(len(result["warnings"]), 1)

    def test_environment_and_method_mismatch(self):
        self.current["environment"]["browser"] = "Other version"
        self.current["method"]["warm_cache"] = "Different"
        result = compare(self.base, self.current)
        self.assertEqual(result["status"], "NOT_COMPARABLE")
        self.assertEqual(result["environment_differences"], ["browser"])
        self.assertEqual(result["method_differences"], ["warm_cache"])
        self.assertEqual(result["metrics"], [])

    def test_bad_report(self):
        for mutate in (
            lambda x: x.update(page_errors_observed=1),
            lambda x: x["ruble_full_route"].update(steps=29),
            lambda x: x["scenarios"].pop("library_search"),
            lambda x: x["scenarios"]["library_search"]["sync_ms"].update(n=19),
            lambda x: x["scenarios"]["library_search"]["sync_ms"].update(min=float("nan")),
        ):
            report = copy.deepcopy(self.base)
            mutate(report)
            with self.assertRaises(ValueError):
                validate(report)


if __name__ == "__main__":
    unittest.main()
