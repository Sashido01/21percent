#!/usr/bin/env python3
"""Compare lab reports without pretending single-run ranges are SLA limits."""
import argparse
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
NAV = ("portal_cache_disabled", "portal_cache_enabled",
       "ruble_cache_disabled", "ruble_cache_enabled")
INTERACTION = ("library_search", "calculator_real", "calculator_reserve",
               "calculator_compound", "calculator_deposit", "calculator_loan",
               "calculator_goal", "calculator_scenario", "ruble_overview_toggle")
NAV_METRICS = ("dom_content_loaded_ms", "load_ms", "ready_sample_ms", "transfer_bytes")
INTERACTION_METRICS = ("sync_ms", "two_frames_ms")


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0


def validate(report):
    if report["schema"] != 1 or not report["commit"] or not report["version"]:
        raise ValueError("Unsupported report")
    if report["page_errors_observed"] != 0:
        raise ValueError("Page errors observed")
    route = report["ruble_full_route"]
    if route["steps"] != 30 or route["final"] is not True or not number(route["duration_ms"]):
        raise ValueError("Incomplete research route")
    env, method = report["environment"], report["method"]
    required_env = ("os", "release", "machine", "logical_cpus", "browser",
                    "viewport", "reduced_motion", "server", "profile")
    required_method = ("navigation_repeats", "interaction_repeats", "interaction_warmups",
                       "p95_min_samples", "cold_cache", "warm_cache",
                       "timing_unit", "transfer_unit")
    if any(key not in env for key in required_env) or any(key not in method for key in required_method):
        raise ValueError("Missing environment or method")
    if method["navigation_repeats"] != 5 or method["interaction_repeats"] != 20:
        raise ValueError("Unexpected sample count for schema 1")
    if set(report["scenarios"]) != set(NAV + INTERACTION):
        raise ValueError("Missing or unexpected scenarios")
    for name in NAV + INTERACTION:
        expected = NAV_METRICS if name in NAV else INTERACTION_METRICS
        metrics = report["scenarios"][name]
        if set(metrics) != set(expected):
            raise ValueError("Unexpected metrics")
        for stat in metrics.values():
            n = 5 if name in NAV else 20
            keys = {"min", "median", "max", "n"} | ({"p95"} if n >= 20 else set())
            if set(stat) != keys or stat["n"] != n:
                raise ValueError("Incomplete summary")
            if not all(number(stat[key]) for key in keys):
                raise ValueError("Invalid metric")
            if not stat["min"] <= stat["median"] <= stat["max"]:
                raise ValueError("Inconsistent range")
            if "p95" in stat and not stat["median"] <= stat["p95"] <= stat["max"]:
                raise ValueError("Inconsistent p95")


def compare(baseline, current):
    validate(baseline)
    validate(current)
    result = {"schema": 1, "baseline_commit": baseline["commit"],
              "current_commit": current["commit"], "status": "OBSERVED",
              "environment_differences": [], "method_differences": [],
              "warnings": [], "metrics": []}
    for section in ("environment", "method"):
        a, b = baseline[section], current[section]
        result[section + "_differences"] = sorted(
            key for key in set(a) | set(b) if a.get(key) != b.get(key))
    if result["environment_differences"] or result["method_differences"]:
        result["status"] = "NOT_COMPARABLE"
        return result

    # These are observed single-run ranges, not statistical confidence intervals.
    # No timing or memory change blocks a release on this initial baseline.
    for name in NAV + INTERACTION:
        for metric, old in baseline["scenarios"][name].items():
            new = current["scenarios"][name][metric]
            delta = round(new["median"] - old["median"], 3)
            row = {"scenario": name, "metric": metric,
                   "baseline_median": old["median"], "current_median": new["median"],
                   "delta": delta}
            if old["median"] > 0:
                row["delta_percent"] = round(100 * delta / old["median"], 2)
            result["metrics"].append(row)
            if new["min"] > old["max"]:
                result["warnings"].append({"scenario": name, "metric": metric,
                    "reason": "entire_current_range_above_initial_range",
                    "baseline_max": old["max"], "current_min": new["min"]})
    if result["warnings"]:
        result["status"] = "REVIEW"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("current", type=Path)
    parser.add_argument("--baseline", type=Path, default=ROOT / "benchmarks/portal-baseline.json")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        baseline = json.loads(args.baseline.read_text(encoding="utf-8"))["report"]
        current = json.loads(args.current.read_text(encoding="utf-8"))
        result = compare(baseline, current)
        data = json.dumps(result, ensure_ascii=False, sort_keys=True, allow_nan=False)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(data + "\n", encoding="utf-8")
        print("PORTAL_COMPARISON " + data, flush=True)
        return 0
    except (OSError, KeyError, TypeError, ValueError, OverflowError) as exc:
        print(json.dumps({"status": "INVALID_REPORT", "error": type(exc).__name__}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
