import copy
import json
import unittest
from pathlib import Path
from maximus_deploy import (WORKER, REPO, Refuse, check_context, exact_pass,
                            inventory, preflight, active_version, validate_config)

SHA = "a" * 40
ENV = {"GITHUB_REPOSITORY": REPO, "GITHUB_REF": "refs/heads/main",
       "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_SHA": SHA}

def run(wf="quality.yml", **changes):
    return {"id": 1, "head_sha": SHA, "head_branch": "main", "event": "push",
            "status": "completed", "conclusion": "success",
            "path": ".github/workflows/" + wf, "repository": {"full_name": REPO},
            "head_repository": {"full_name": REPO}} | changes

def page(names, total=None, n=1):
    return {"result": [{"name": name} for name in names],
            "result_info": {"page": n, "total_count": len(names) if total is None else total}}

class Guards(unittest.TestCase):
    def test_exact_run_and_independent_readback(self):
        def api(path, **params):
            return run() if path == "actions/runs/1" else {"workflow_runs": [run()]}
        self.assertEqual(exact_pass(SHA, "quality.yml", api), 1)
        for change in ({"head_sha": "b"*40}, {"event": "pull_request"}, {"head_branch": "feature"},
                       {"path": ".github/workflows/other.yml"}, {"conclusion": "failure"},
                       {"head_repository": {"full_name": "fork/repo"}}, {"status": "in_progress"}):
            def bad(path, **params):
                return run(**change) if path == "actions/runs/1" else {"workflow_runs": [run()]}
            with self.assertRaises(Refuse):
                exact_pass(SHA, "quality.yml", bad)

    def test_context_blocks_branch_event_stale_sha_and_wrong_tag(self):
        def never(*args, **kwargs):
            self.fail("unexpected API call")
        for change in ({"GITHUB_REF": "refs/heads/feature"}, {"GITHUB_EVENT_NAME": "pull_request"},
                       {"GITHUB_REPOSITORY": "fork/repo"}, {"GITHUB_SHA": "b"*40}):
            with self.assertRaises(Refuse):
                check_context(SHA, ENV | change, SHA, "0.1.90", never)
        with self.assertRaisesRegex(Refuse, "MAIN_MOVED"):
            check_context(SHA, ENV, SHA, "0.1.90", lambda *_a, **_kw: {"commit": {"sha": "b"*40}})
        def wrong_tag(path, **params):
            return {"commit": {"sha": SHA}} if path == "branches/main" else {"object": {"type": "commit", "sha": "b"*40}}
        with self.assertRaisesRegex(Refuse, "TAG"):
            check_context(SHA, ENV, SHA, "0.1.90", wrong_tag)

    def test_inventory_complete_or_refused(self):
        self.assertFalse(inventory(lambda _: page([])))
        self.assertTrue(inventory(lambda _: page([WORKER])))
        first = ["other-" + str(i) for i in range(100)]
        self.assertTrue(inventory(lambda path: page(first, 101) if "page=1&" in path else page([WORKER], 101, 2)))
        for result in ({"result": []}, page([], 1), page([WORKER, WORKER]), page([], 0, 2)):
            with self.assertRaises(Refuse):
                inventory(lambda _: result)

    def test_preflight_validates_public_address(self):
        def read(path):
            return {"result": {"subdomain": "test-subdomain"}} if path == "subdomain" else page([])
        self.assertEqual(preflight(read), (False, "https://" + WORKER + ".test-subdomain.workers.dev"))
        with self.assertRaises(Refuse):
            preflight(lambda _: {"result": {"subdomain": "bad.example/"}})

    def test_deployment_version_must_be_single_valid_version(self):
        uid = "12345678-1234-1234-1234-123456789abc"
        def read(versions):
            return lambda _: {"result": {"deployments": [{"versions": versions}]}}
        self.assertEqual(active_version(read([{"version_id": uid, "percentage": 100}])), uid)
        for versions in ([], [{"version_id": uid, "percentage": 50}], [{"version_id": "bad", "percentage": 100}]):
            with self.assertRaises(Refuse):
                active_version(read(versions))

    def test_config_initial_only(self):
        config = json.loads((Path(__file__).resolve().parents[1] / "wrangler.jsonc").read_text())
        validate_config(config)
        for change in ({"name": "another"}, {"vars": {"MAXIMUS_ENABLED": "1"}},
                       {"routes": ["example.com/*"]}, {"migrations": []}, {"preview_urls": True}):
            with self.assertRaises(Refuse):
                validate_config(config | change)

if __name__ == "__main__":
    unittest.main()
