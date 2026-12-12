import unittest
from maximus_deploy import Refuse
from maximus_registration_worker import WORKFLOW, WORKFLOW_NAME, CONFIRMATION, check_registration_context
from maximus_recovered_provenance import RECOVERY_RECORD
from repository_maintenance import REPO

SHA = "a" * 40
TARGET = RECOVERY_RECORD["target_id"]
ENV = {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": REPO, "GITHUB_REF": "refs/heads/main",
       "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_SHA": SHA, "GITHUB_WORKFLOW_SHA": SHA,
       "GITHUB_WORKFLOW_REF": REPO + "/" + WORKFLOW + "@refs/heads/main",
       "GITHUB_RUN_ATTEMPT": "1", "GITHUB_RUN_ID": "123", "CUTOVER_CONFIRMATION": CONFIRMATION}


class RegistrationAdmission(unittest.TestCase):
    def fixtures(self):
        workflow = {"id": 456, "path": WORKFLOW, "state": "active"}
        history = {"total_count": 1, "workflow_runs": [{"id": 123}]}
        run = {"id": 123, "workflow_id": 456, "run_attempt": 1, "path": WORKFLOW,
               "event": "workflow_dispatch", "head_branch": "main", "head_sha": SHA,
               "status": "in_progress", "conclusion": None,
               "repository": {"full_name": REPO}, "head_repository": {"full_name": REPO}}
        def request(path, **kw):
            return {"actions/workflows/" + WORKFLOW_NAME: workflow,
                    "actions/workflows/456/runs": history, "actions/runs/123": run}[path]
        return workflow, history, run, request

    def test_exact_first_run(self):
        _, _, _, request = self.fixtures()
        self.assertTrue(check_registration_context(ENV, SHA, TARGET, request=request))

    def test_untrusted_context_does_not_read_network(self):
        def request(*args, **kw):
            self.fail("unexpected request")
        for patch in ({"GITHUB_RUN_ATTEMPT": "2"}, {"GITHUB_WORKFLOW_SHA": "b"*40},
                      {"GITHUB_WORKFLOW_REF": "other"}, {"CUTOVER_CONFIRMATION": ""},
                      {"GITHUB_RUN_ID": "0"}):
            with self.assertRaises(Refuse):
                check_registration_context(ENV | patch, SHA, TARGET, request=request)

    def test_prior_dispatch_or_missing_history_refuses(self):
        for value in ({"total_count": 2, "workflow_runs": [{"id": 123}, {"id": 122}]},
                      {"total_count": 0, "workflow_runs": []},
                      {"total_count": 1, "workflow_runs": [{"id": 122}]}):
            _, history, _, request = self.fixtures()
            history.update(value)
            with self.assertRaisesRegex(Refuse, "REGISTRATION_HISTORY_REQUIRES_REVIEW"):
                check_registration_context(ENV, SHA, TARGET, request=request)

    def test_workflow_or_run_mismatch_refuses(self):
        workflow, _, _, request = self.fixtures()
        workflow["state"] = "disabled_manually"
        with self.assertRaises(Refuse):
            check_registration_context(ENV, SHA, TARGET, request=request)
        for patch in ({"run_attempt": 2}, {"head_sha": "b"*40}, {"status": "completed"},
                      {"head_repository": {"full_name": "other/repo"}}):
            _, _, run, request = self.fixtures()
            run.update(patch)
            with self.assertRaisesRegex(Refuse, "REGISTRATION_RUN_NOT_VERIFIED"):
                check_registration_context(ENV, SHA, TARGET, request=request)


if __name__ == "__main__":
    unittest.main()
