import unittest
from maximus_deploy import Refuse, WORKER
from maximus_activate import activate_once, APPROVED_URL, DEPLOYMENTS, VERSIONS
from maximus_version_safety import INITIAL_VERSION
from test_maximus_stage import fixture, TARGET, DIGEST

DEPLOYMENT = "32345678-1234-1234-1234-123456789abc"
OTHER = "42345678-1234-1234-1234-123456789abc"


class Activate(unittest.TestCase):
    def fixtures(self, *, active=None, bad_target=None, telegram=None,
                 write=None, evidence=None):
        calls = []
        active_ids = iter(active if active is not None else
                          (INITIAL_VERSION, INITIAL_VERSION, TARGET, TARGET, TARGET))
        def read(path):
            calls.append(path)
            if path == DEPLOYMENTS + "?per_page=1":
                return {"result": {"deployments": [{"versions": [
                    {"version_id": next(active_ids), "percentage": 100}]}]}}
            if path == VERSIONS + INITIAL_VERSION + "?include=modules":
                return {"result": fixture()}
            if path == VERSIONS + TARGET + "?include=modules":
                return {"result": fixture(True) if bad_target is None else bad_target}
            self.fail("unexpected path")
        def create(path, payload):
            calls.append(("POST", path, payload))
            if write is not None:
                return write()
            return {"success": True, "result": {"id": DEPLOYMENT,
                "strategy": "percentage", "versions": payload["versions"]}}
        def tg():
            calls.append("telegram")
            return ({"identity": True, "url": "", "has_custom_certificate": False,
                     "pending_update_count": 7} if telegram is None else telegram)
        def probe(url):
            calls.append(("probe", url))
            return ({"unauthorized": 403, "authenticated_invalid": 400,
                     "exact_body_no_store": True} if evidence is None else evidence)
        return (read, create, tg, probe), calls

    def execute(self, **kw):
        args, calls = self.fixtures(**kw)
        return activate_once(*args, TARGET, digest=DIGEST), calls

    def test_exact_single_write_and_probe(self):
        result, calls = self.execute()
        self.assertEqual(result, {"status": "ACTIVE", "reason": "WEBHOOK_NOT_REGISTERED",
                                  "write_attempted": True, "version_id": TARGET,
                                  "deployment_id": DEPLOYMENT})
        self.assertEqual([x for x in calls if isinstance(x, tuple) and x[0]=="POST"],
                         [("POST", DEPLOYMENTS, {"strategy": "percentage",
                             "versions": [{"version_id": TARGET, "percentage": 100}]})])
        self.assertIn(("probe", APPROVED_URL), calls)
        self.assertEqual(calls.count("telegram"), 2)

    def test_invalid_target_or_initial_drift_refused_without_write(self):
        for target in ("latest", INITIAL_VERSION):
            args, calls = self.fixtures()
            with self.assertRaises(Refuse):
                activate_once(*args, target, digest=DIGEST)
            self.assertEqual(calls, [])
        for active in ((OTHER,), (INITIAL_VERSION, OTHER)):
            args, calls = self.fixtures(active=active)
            with self.assertRaisesRegex(Refuse, "ACTIVE_VERSION_CHANGED"):
                activate_once(*args, TARGET, digest=DIGEST)
            self.assertFalse(any(isinstance(x, tuple) for x in calls))

    def test_namespace_or_telegram_drift_refused(self):
        target = fixture(True)
        target["bindings"][0]["namespace_id"] = "b" * 32
        args, calls = self.fixtures(bad_target=target)
        with self.assertRaisesRegex(Refuse, "DO_NAMESPACE_CHANGED"):
            activate_once(*args, TARGET, digest=DIGEST)
        self.assertFalse(any(isinstance(x, tuple) for x in calls))
        for info in ({"identity": False}, {"identity": True, "url": APPROVED_URL,
                     "has_custom_certificate": False, "pending_update_count": 0}):
            args, calls = self.fixtures(telegram=info)
            with self.assertRaisesRegex(Refuse, "TELEGRAM_NOT_READY"):
                activate_once(*args, TARGET, digest=DIGEST)
            self.assertFalse(any(isinstance(x, tuple) for x in calls))

    def test_uncertain_write_read_back_not_repeated(self):
        def fail():
            raise RuntimeError("private secret")
        for write in (fail, lambda: {"success": False}, lambda: {"success": True,
                        "result": {"id": DEPLOYMENT, "versions": []}}):
            result, calls = self.execute(write=write)
            self.assertEqual(result["reason"], "DEPLOY_WRITE_UNCERTAIN")
            self.assertEqual(sum(isinstance(x, tuple) and x[0]=="POST" for x in calls), 1)
            self.assertNotIn(("probe", APPROVED_URL), calls)
            self.assertNotIn("private secret", str(result))

    def test_write_success_but_not_active_never_passes(self):
        result, calls = self.execute(active=(INITIAL_VERSION, INITIAL_VERSION, OTHER))
        self.assertEqual(result["reason"], "DEPLOY_ACTIVE_VERSION_MISMATCH")
        self.assertNotIn(("probe", APPROVED_URL), calls)
        result, _ = self.execute(active=(INITIAL_VERSION, INITIAL_VERSION))
        self.assertEqual(result["reason"], "DEPLOY_READBACK_UNAVAILABLE")

    def test_failed_probe_or_active_change_after_switch_requires_review(self):
        for options in ({"evidence": {"unauthorized": 503, "authenticated_invalid": 400,
                                    "exact_body_no_store": True}},
                        {"evidence": {"unauthorized": 403, "authenticated_invalid": 200,
                                    "exact_body_no_store": True}},
                        {"evidence": {"unauthorized": 403, "authenticated_invalid": 400,
                                    "exact_body_no_store": False}},
                        {"active": (INITIAL_VERSION, INITIAL_VERSION, TARGET, TARGET, OTHER)}):
            result, calls = self.execute(**options)
            self.assertEqual(result["reason"], "ENABLED_READBACK_FAILED")
            self.assertEqual(result["status"], "REVIEW")
            self.assertEqual(sum(isinstance(x, tuple) and x[0]=="POST" for x in calls), 1)


if __name__ == "__main__":
    unittest.main()
