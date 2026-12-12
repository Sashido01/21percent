import unittest
from unittest.mock import patch
from maximus_deploy import Refuse
from maximus_activate import DEPLOYMENTS
from maximus_stage import INITIAL_DIGEST
from maximus_stage_recovery import stamp
from maximus_activation_recovery import (
    ORIGIN_SHA, ORIGIN_RUN, ORIGIN_JOB, ORIGIN_WORKFLOW, ORIGIN_PATH, TARGET,
    verify_failed_activation, read_exact_deployment, recover_activation)
from repository_maintenance import REPO

MAIN = "a" * 40
DEPLOY = "12345678-1234-1234-1234-123456789abc"
OTHER = "22345678-1234-1234-1234-123456789abc"
START = stamp("2026-12-12T17:25:45Z")
END = stamp("2026-12-12T17:26:05Z")
ABSENT = {"identity": True, "url": "", "has_custom_certificate": False, "pending_update_count": 0}
EVIDENCE = {"version": TARGET, "module_sha256": INITIAL_DIGEST, "enabled": True,
            "bindings_verified": True, "namespace_verified": True,
            "unauthorized_status": 403, "authenticated_invalid_status": 400}


def deployment(identifier=DEPLOY, **kw):
    return {"id": identifier, "source": "api", "strategy": "percentage",
            "created_on": "2026-12-12T17:26:01Z",
            "versions": [{"version_id": TARGET, "percentage": 100}], **kw}


class Recovery(unittest.TestCase):
    def fixtures(self):
        run = {"id": ORIGIN_RUN, "run_attempt": 1, "workflow_id": ORIGIN_WORKFLOW,
               "path": ORIGIN_PATH, "event": "workflow_dispatch", "head_sha": ORIGIN_SHA,
               "head_branch": "main", "status": "completed", "conclusion": "failure",
               "repository": {"full_name": REPO}, "head_repository": {"full_name": REPO}}
        common = {"run_id": ORIGIN_RUN, "run_attempt": 1, "head_sha": ORIGIN_SHA,
                  "status": "completed"}
        steps = [{"name": name, "status": "completed", "conclusion": conclusion,
                  "started_at": START.isoformat(), "completed_at": END.isoformat()}
                 for name, conclusion in (
                     ("Read-only Telegram readiness before activation", "success"),
                     ("Inspect staged version without Telegram credentials", "skipped"),
                     ("Activate exact staged version once", "failure"),
                     ("Verify active version without bot token", "skipped"),
                     ("Roll back to initial disabled version before webhook", "skipped"))]
        jobs = {"total_count": 2, "jobs": [
            common | {"name": "gate", "conclusion": "success"},
            common | {"name": "activation", "id": ORIGIN_JOB, "conclusion": "failure", "steps": steps}]}
        def request(path, **kw):
            return {"branches/main": {"commit": {"sha": MAIN}},
                    "git/ref/tags/v0.1.96": {"object": {"type": "commit", "sha": ORIGIN_SHA}},
                    "actions/runs/" + str(ORIGIN_RUN): run,
                    "actions/runs/" + str(ORIGIN_RUN) + "/attempts/1/jobs": jobs}[path]
        def command(*args):
            return {("rev-parse", "HEAD"): MAIN, ("rev-list", "--first-parent", MAIN): MAIN+"\n"+ORIGIN_SHA,
                    ("show", ORIGIN_SHA+":VERSION"): "0.1.96"}[args]
        return run, jobs, request, command

    def test_exact_failed_origin(self):
        _, _, request, command = self.fixtures()
        with patch("maximus_activation_recovery.exact_pass", return_value=1) as ci:
            self.assertEqual(verify_failed_activation(MAIN, request=request, command=command), (START, END))
            self.assertEqual(ci.call_count, 3)

    def test_wrong_origin_or_step_refused(self):
        for changes in ({"conclusion": "success"}, {"run_attempt": 2}, {"head_sha": MAIN}):
            run, _, request, command = self.fixtures()
            run.update(changes)
            with patch("maximus_activation_recovery.exact_pass", return_value=1), self.assertRaises(Refuse):
                verify_failed_activation(MAIN, request=request, command=command)
        _, jobs, request, command = self.fixtures()
        jobs["jobs"][1]["steps"][2]["conclusion"] = "success"
        with patch("maximus_activation_recovery.exact_pass", return_value=1), self.assertRaises(Refuse):
            verify_failed_activation(MAIN, request=request, command=command)

    def test_deployment_list_and_detail_required(self):
        for row, detail, accepted in (
            (deployment(), deployment(), True),
            (deployment(created_on="2026-12-12T17:26:06Z"), deployment(), False),
            (deployment(), deployment(OTHER), False),
            (deployment(source="other"), deployment(), False),
            (deployment(versions=[{"version_id": TARGET, "percentage": 99}]), deployment(), False)):
            def read(path):
                return {"result": {"deployments": [row]} if path.endswith("?per_page=1") else detail}
            if accepted:
                self.assertEqual(read_exact_deployment(read, TARGET, START, END)[0], DEPLOY)
            else:
                with self.assertRaises(Refuse):
                    read_exact_deployment(read, TARGET, START, END)

    def exercise(self, *, changed=False, telegram=ABSENT, evidence=EVIDENCE):
        calls = []
        def read(path):
            calls.append(path)
            if path == DEPLOYMENTS + "?per_page=1":
                identifier = OTHER if changed and calls.count(path) == 2 else DEPLOY
                return {"result": {"deployments": [deployment(identifier)]}}
            self.assertIn(path, (DEPLOYMENTS + "/" + DEPLOY, DEPLOYMENTS + "/" + OTHER))
            return {"result": deployment(path.split("/")[-1])}
        result = recover_activation(read, lambda: telegram, lambda: None, TARGET, MAIN, "synthetic",
            origin=lambda _: (START, END), provenance=lambda *a: {"target": TARGET, "module_sha256": INITIAL_DIGEST},
            inventory=lambda *a: None, verify=lambda *a, **k: evidence)
        self.assertEqual(len(calls), 4)
        return result

    def test_recovered_state_not_write_ack(self):
        result = self.exercise()
        self.assertEqual(result["status"], "ACTIVE_READBACK_VERIFIED")
        self.assertEqual(result["deployment_id"], DEPLOY)
        self.assertFalse(result["write_acknowledgement_verified"])
        self.assertFalse(result["webhook_registered"])

    def test_changed_deployment_or_webhook_or_probe_refused(self):
        for kwargs in ({"changed": True}, {"telegram": ABSENT | {"url": "https://example.invalid"}},
                       {"evidence": EVIDENCE | {"authenticated_invalid_status": 200}}):
            with self.assertRaises(Refuse):
                self.exercise(**kwargs)


if __name__ == "__main__":
    unittest.main()
