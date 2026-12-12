import unittest
from maximus_deploy import Refuse, WORKER
from maximus_activate import VERSIONS, DEPLOYMENTS, APPROVED_URL
from maximus_stage_recovery import recover_staged, STAGE_RUN, STAGE_JOB, STAGE_START, STAGE_END
from maximus_version_safety import INITIAL_VERSION
from test_maximus_stage import fixture, TARGET, DIGEST

CREATED = "2026-12-12T10:36:15.100Z"


class Recovery(unittest.TestCase):
    def fixtures(self, failure=""):
        calls = []
        def read(path):
            calls.append(path)
            if path == "subdomain":
                return {"result": {"subdomain": "malyshev-lex"}}
            if path.startswith("workers?page="):
                return {"result": [{"name": WORKER}], "result_info": {"page": 1, "total_count": 1}}
            if path == DEPLOYMENTS + "?per_page=1":
                active = TARGET if failure == "active" else INITIAL_VERSION
                return {"result": {"deployments": [{"versions": [
                    {"version_id": active, "percentage": 100}]}]}}
            if path.endswith("/subdomain"):
                return {"result": {"enabled": True, "previews_enabled": failure == "route"}}
            if path == VERSIONS.rstrip("/") + "?page=1&per_page=20":
                rows = [{"id": INITIAL_VERSION}, {"id": TARGET, "created_on":
                        STAGE_END if failure == "time-match" else "2026-12-12T10:37:00Z"
                        if failure == "time" else CREATED}]
                if failure == "extra":
                    rows.append({"id": "42345678-1234-1234-1234-123456789abc"})
                return {"result": rows, "result_info": {"page": 1, "total_count": len(rows)}}
            if path == VERSIONS + INITIAL_VERSION + "?include=modules":
                return {"result": fixture()}
            if path == VERSIONS + TARGET + "?include=modules":
                value = fixture(True)
                value["created_on"] = CREATED
                if failure == "namespace":
                    value["bindings"][0]["namespace_id"] = "b" * 32
                return {"result": value}
            if path.endswith("/settings"):
                return {"result": fixture(failure != "legacy")}
            self.fail("unexpected path " + path)
        def probe(url, method, path, status, body):
            calls.append(("probe", method, path, status))
            self.assertEqual(url + "/telegram", APPROVED_URL)
            return failure != "probe"
        return read, probe, calls

    def test_latest_enabled_but_initial_actively_disabled(self):
        read, probe, calls = self.fixtures()
        result = recover_staged(read, digest=DIGEST, probe=probe, sleep=lambda _: None)
        self.assertEqual(result["target"], TARGET)
        self.assertEqual(result["initial"], INITIAL_VERSION)
        self.assertEqual(result["failed_stage_run"], STAGE_RUN)
        self.assertEqual(result["failed_stage_job"], STAGE_JOB)
        self.assertEqual([x for x in calls if isinstance(x, tuple)], [
            ("probe", "GET", "/", 404), ("probe", "GET", "/telegram", 405),
            ("probe", "POST", "/telegram", 503)])
        self.assertEqual(calls.count("scripts/" + WORKER + "/settings"), 1)

    def test_refuse_unknown_inventory_time_namespace_or_route(self):
        for failure, reason in (("extra", "EXACT_RECOVERY_INVENTORY_REQUIRED"),
                                ("time", "VERSION_NOT_CREATED_DURING_STAGE"),
                                ("time-match", "VERSION_CREATION_TIME_MISMATCH"),
                                ("namespace", "DO_NAMESPACE_CHANGED"),
                                ("route", "ROUTE_READBACK_REQUIRED"),
                                ("legacy", "UNEXPECTED_BINDINGS"),
                                ("active", "ACTIVE_VERSION_CHANGED")):
            read, probe, _ = self.fixtures(failure)
            with self.subTest(failure=failure), self.assertRaisesRegex(Refuse, reason):
                recover_staged(read, digest=DIGEST, probe=probe, sleep=lambda _: None)

    def test_public_failure_never_waived(self):
        read, probe, calls = self.fixtures("probe")
        with self.assertRaisesRegex(Refuse, "DISABLED_PUBLIC_PROBES_FAILED"):
            recover_staged(read, digest=DIGEST, probe=probe, sleep=lambda _: None)
        self.assertEqual(len([v for v in calls if isinstance(v, tuple)]), 9)


if __name__ == "__main__":
    unittest.main()
