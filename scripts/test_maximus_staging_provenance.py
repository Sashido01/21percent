import unittest
from copy import deepcopy
from unittest.mock import patch
from maximus_deploy import Refuse
from maximus_stage import INITIAL_DIGEST
from maximus_version_safety import INITIAL_VERSION
from maximus_staging_provenance import verify_staging_provenance, STAGING_WORKFLOW, STAGING_PATH
from repository_maintenance import REPO
from test_maximus_stage import TARGET

MAIN = "a" * 40
SOURCE = "b" * 40
RECORD = {"source_sha": SOURCE, "run_id": 123, "attempt": 1, "job_id": 456,
          "initial_id": INITIAL_VERSION, "target_id": TARGET, "digest": INITIAL_DIGEST}


class Provenance(unittest.TestCase):
    def fixtures(self):
        run = {"id": 123, "run_attempt": 1, "workflow_id": STAGING_WORKFLOW,
               "path": STAGING_PATH, "event": "workflow_dispatch", "head_branch": "main",
               "head_sha": SOURCE, "status": "completed", "conclusion": "success",
               "repository": {"full_name": REPO}, "head_repository": {"full_name": REPO}}
        job = {"run_id": 123, "run_attempt": 1, "head_sha": SOURCE,
               "status": "completed", "conclusion": "success"}
        jobs = {"total_count": 2, "jobs": [job | {"name": "gate", "id": 789},
                job | {"name": "staging", "id": 456, "steps": [
                    {"name": name, "status": "completed", "conclusion": result}
                    for name, result in (
                      ("Read-only Telegram readiness before staging", "success"),
                      ("Inspect exact disabled version without Telegram credentials", "skipped"),
                      ("Create one inactive version without deploying", "success"))]}]}
        def request(path, **kw):
            if path == "branches/main":
                return {"commit": {"sha": MAIN}}
            if path == "git/ref/tags/v0.1.94":
                return {"object": {"type": "commit", "sha": SOURCE}}
            if path == "actions/runs/123":
                return run
            if path == "actions/runs/123/attempts/1/jobs":
                return jobs
            self.fail("unexpected request " + path)
        def command(*args):
            if args == ("rev-parse", "HEAD"):
                return MAIN
            if args == ("rev-list", "--first-parent", MAIN):
                return MAIN + "\n" + SOURCE
            if args == ("show", SOURCE + ":VERSION"):
                return "0.1.94"
            self.fail("unexpected git command")
        return run, jobs, request, command

    def execute(self, request, command, record=RECORD):
        with patch("maximus_staging_provenance.exact_pass", return_value=1) as ci:
            result = verify_staging_provenance(TARGET, MAIN, record=record,
                                               request=request, command=command)
        self.assertEqual(ci.call_count, 3)
        return result

    def test_exact_record_and_run(self):
        _, _, request, command = self.fixtures()
        result = self.execute(request, command)
        self.assertEqual(result["target"], TARGET)
        self.assertEqual(result["source_sha"], SOURCE)
        self.assertEqual(result["job_id"], 456)

    def test_missing_or_wrong_record_refused(self):
        for record in (None, RECORD | {"digest": "c" * 64},
                       RECORD | {"target_id": INITIAL_VERSION},
                       RECORD | {"run_id": True}, RECORD | {"extra": "unknown"}):
            with self.assertRaises(Refuse):
                verify_staging_provenance(TARGET, MAIN, record=record,
                    request=lambda *_: self.fail("unexpected request"),
                    command=lambda *_: self.fail("unexpected command"))

    def test_wrong_run_or_attempt_refused(self):
        for update in ({"event": "pull_request"}, {"head_branch": "other"},
                       {"head_sha": MAIN}, {"workflow_id": 1}, {"run_attempt": 2},
                       {"path": "other.yml"}, {"conclusion": "failure"},
                       {"head_repository": {"full_name": "other/fork"}}):
            run, _, request, command = self.fixtures()
            run.update(update)
            with self.assertRaisesRegex(Refuse, "STAGING_RUN_NOT_VERIFIED"):
                self.execute(request, command)

    def test_inspect_only_or_failed_stage_refused(self):
        for index, result in ((0, "skipped"), (1, "success"), (2, "skipped"), (2, "failure")):
            _, jobs, request, command = self.fixtures()
            jobs["jobs"][1]["steps"][index]["conclusion"] = result
            with self.assertRaisesRegex(Refuse, "STAGING_OPERATION_NOT_VERIFIED"):
                self.execute(request, command)

    def test_wrong_job_or_incomplete_inventory_refused(self):
        for key in ("id", "run_attempt", "head_sha", "conclusion"):
            _, jobs, request, command = self.fixtures()
            jobs["jobs"][1][key] = 999
            with self.assertRaises(Refuse):
                self.execute(request, command)
        _, jobs, request, command = self.fixtures()
        jobs["total_count"] = 3
        with self.assertRaisesRegex(Refuse, "STAGING_JOBS_NOT_VERIFIED"):
            self.execute(request, command)


if __name__ == "__main__":
    unittest.main()
