import json
import tempfile
import unittest
from pathlib import Path

from measure_portal import (summarize, summarize_records, resource_summary, compare_resources,
                            navigation_resource_totals, baseline_provenance,
                            navigation_phases, paired_phase_summary, NAV_PHASE_BOUNDARIES,
                            renderer_delta, paired_renderer_summary, RENDERER_DURATIONS,
                            RENDERER_COUNTS)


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


class NavigationPhasesTest(unittest.TestCase):
    def sample(self, offset=0):
        timing = {"startTime": 0, "responseStart": 3, "responseEnd": 8,
                  "domInteractive": 20 + offset, "domContentLoadedEventStart": 24 + offset,
                  "domContentLoadedEventEnd": 25 + offset, "domComplete": 30 + offset,
                  "loadEventStart": 31 + offset, "loadEventEnd": 32 + offset}
        return {"navigation_timing": timing, "ready_sample_ms": 50 + offset,
                "load_ms": timing["loadEventEnd"],
                "dom_content_loaded_ms": timing["domContentLoadedEventEnd"]}

    def test_intervals_reconcile_and_response_not_added(self):
        phases = navigation_phases(self.sample())
        self.assertEqual(sum(phases[key] for key, _, _ in NAV_PHASE_BOUNDARIES), 50)
        self.assertEqual(phases["navigation_to_interactive_ms"], 20)
        self.assertEqual(phases["document_response_window_ms"], 5)
        self.assertEqual(phases["load_to_ready_ms"], 18)
        # Streaming response may overlap document parsing.
        sample = self.sample()
        sample["navigation_timing"]["responseEnd"] = 22
        self.assertEqual(navigation_phases(sample)["document_response_end_ms"], 22)

    def test_zero_duration_allowed(self):
        sample = self.sample()
        sample["navigation_timing"]["loadEventStart"] = 32
        self.assertEqual(navigation_phases(sample)["load_handler_window_ms"], 0)

    def test_reject_incomplete_nonmonotonic_and_bad_types(self):
        for key, bad in (("domInteractive", 99), ("domInteractive", -1),
                         ("responseEnd", 2), ("responseStart", True),
                         ("domComplete", float("nan")), ("startTime", 1),
                         ("loadEventEnd", 31), ("domInteractive", "20")):
            sample = self.sample()
            sample["navigation_timing"][key] = bad
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                navigation_phases(sample)
        sample = self.sample()
        del sample["navigation_timing"]["domComplete"]
        with self.assertRaises(ValueError):
            navigation_phases(sample)

    def test_paired_signed_deltas_and_count(self):
        baseline = [self.sample(i) for i in range(5)]
        current = [self.sample(i + delta) for i, delta in enumerate([-3, -1, 0, 2, 4])]
        result = paired_phase_summary({"baseline": baseline, "current": current})
        self.assertEqual(result["paired_delta"]["navigation_to_interactive_ms"],
                         {"n": 5, "min": -3, "median": 0, "max": 4})
        self.assertEqual(result["paired_delta"]["document_response_window_ms"]["median"], 0)
        with self.assertRaises(ValueError):
            paired_phase_summary({"baseline": baseline, "current": current[:-1]})
        with self.assertRaises(ValueError):
            paired_phase_summary({"baseline": baseline})



class RendererWorkTest(unittest.TestCase):
    def snapshot(self, offset=0, isolate="same"):
        values = {"Timestamp": 100 + offset,
                  **{key: 10 + offset for key in RENDERER_DURATIONS},
                  **{key: 3 + offset for key in RENDERER_COUNTS}}
        return isolate, [{"name": key, "value": value} for key, value in values.items()]

    def test_seconds_and_counts(self):
        result = renderer_delta(self.snapshot(), self.snapshot(1))
        self.assertEqual(result["window_ms"], 1000)
        self.assertEqual(result["ScriptDuration_ms"], 1000)
        self.assertEqual(result["LayoutCount"], 1)

    def test_changed_isolate_is_not_comparable(self):
        self.assertIsNone(renderer_delta(self.snapshot(), self.snapshot(1, "other")))
        row = renderer_delta(self.snapshot(), self.snapshot(1))
        report = paired_renderer_summary({"baseline": [row] * 5, "current": [None] + [row] * 4})
        self.assertEqual(report["status"], "NOT_COMPARABLE")
        self.assertEqual(report["changed_isolate_pairs"], 1)
        self.assertNotIn("paired_delta", report)

    def test_reject_invalid_snapshots(self):
        with self.assertRaisesRegex(ValueError, "monotonic"):
            renderer_delta(self.snapshot(2), self.snapshot(1))
        isolate, rows = self.snapshot(1)
        for invalid in (rows[:-1], rows + [rows[0]],
                        [{**r, "value": True} if r["name"] == "ScriptDuration" else r for r in rows],
                        [{**r, "value": 1.5} if r["name"] == "LayoutCount" else r for r in rows]):
            with self.assertRaises(ValueError):
                renderer_delta(self.snapshot(), (isolate, invalid))

    def test_signed_pairs(self):
        baseline = [renderer_delta(self.snapshot(), self.snapshot(2)) for _ in range(5)]
        current = [renderer_delta(self.snapshot(), self.snapshot(i)) for i in (1, 1, 2, 3, 4)]
        report = paired_renderer_summary({"baseline": baseline, "current": current})
        self.assertEqual(report["status"], "OBSERVED")
        self.assertEqual(report["paired_delta"]["LayoutCount"],
                         {"n": 5, "min": -1, "median": 0, "max": 2})
        with self.assertRaises(ValueError):
            paired_renderer_summary({"baseline": baseline, "current": current[:-1]})


if __name__ == "__main__":
    unittest.main()
