"""Read-only admission and Worker evidence for the protected webhook runner.

No production workflow is supplied by this draft. A missing workflow, trial
record, or any previous registration run fails closed. Never prints secrets.
"""
import json
import os
import re
from maximus_deploy import Cloudflare, ROOT, Refuse, require, check_context
from maximus_cutover_provenance import verify_registration_worker
from maximus_recovered_provenance import RECOVERY_RECORD
from repository_maintenance import REPO, SHA, api, git

WORKFLOW = ".github/workflows/maximus-webhook-registration.yml"
WORKFLOW_NAME = "maximus-webhook-registration.yml"
CONFIRMATION = "REGISTER_MAXIMUS_WEBHOOK_ONCE"


def check_registration_context(env, expected, target, *, request=api):
    require(isinstance(expected, str) and SHA.fullmatch(expected)
            and target == RECOVERY_RECORD["target_id"], "EXACT_REGISTRATION_INPUT_REQUIRED")
    run_id = env.get("GITHUB_RUN_ID", "")
    require(env.get("GITHUB_ACTIONS") == "true"
            and env.get("GITHUB_REPOSITORY") == REPO
            and env.get("GITHUB_REF") == "refs/heads/main"
            and env.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
            and env.get("GITHUB_SHA") == expected
            and env.get("GITHUB_WORKFLOW_REF") == REPO + "/" + WORKFLOW + "@refs/heads/main"
            and env.get("GITHUB_WORKFLOW_SHA") == expected
            and env.get("GITHUB_RUN_ATTEMPT") == "1"
            and isinstance(run_id, str) and re.fullmatch(r"[1-9][0-9]{0,19}", run_id)
            and env.get("CUTOVER_CONFIRMATION") == CONFIRMATION,
            "TRUSTED_REGISTRATION_WORKFLOW_REQUIRED")
    run_id = int(run_id)
    workflow = request("actions/workflows/" + WORKFLOW_NAME)
    wf_id = workflow.get("id")
    require(type(wf_id) is int and wf_id > 0 and workflow.get("path") == WORKFLOW
            and workflow.get("state") == "active", "REGISTRATION_WORKFLOW_NOT_VERIFIED")
    history = request("actions/workflows/" + str(wf_id) + "/runs", per_page=100)
    rows = history.get("workflow_runs")
    # Conservative first-ever run only; even a prior failed/ambiguous dispatch
    # requires a separate reviewed recovery decision, never an automatic retry.
    require(history.get("total_count") == 1 and isinstance(rows, list) and len(rows) == 1
            and isinstance(rows[0], dict) and rows[0].get("id") == run_id,
            "REGISTRATION_HISTORY_REQUIRES_REVIEW")
    run = request("actions/runs/" + str(run_id))
    require(isinstance(run, dict) and run.get("id") == run_id
            and run.get("run_attempt") == 1 and run.get("workflow_id") == wf_id
            and run.get("path") == WORKFLOW and run.get("event") == "workflow_dispatch"
            and run.get("head_branch") == "main" and run.get("head_sha") == expected
            and run.get("status") == "in_progress" and run.get("conclusion") is None
            and (run.get("repository") or {}).get("full_name") == REPO
            and (run.get("head_repository") or {}).get("full_name") == REPO,
            "REGISTRATION_RUN_NOT_VERIFIED")
    return True


def registration_worker(env, *, request=api, command=git, context=check_context,
                        cloud=Cloudflare, verify=verify_registration_worker):
    expected = env.get("EXPECTED_SHA", "")
    target = env.get("TARGET_VERSION", "")
    check_registration_context(env, expected, target, request=request)
    context(expected, env, command("rev-parse", "HEAD"),
            (ROOT / "VERSION").read_text().strip(), request=request)
    cf = cloud(env.get("CLOUDFLARE_ACCOUNT_ID", ""), env.get("CLOUDFLARE_API_TOKEN", ""))
    evidence = verify(cf.read, target, expected, env.get("TELEGRAM_WEBHOOK_SECRET", ""))
    check_registration_context(env, expected, target, request=request)
    return evidence


if __name__ == "__main__":
    try:
        # Only the fixed evidence fields emitted by verify_registration_worker.
        result = registration_worker(os.environ)
        print(json.dumps(result, sort_keys=True), flush=True)
    except Exception:
        print("MAXIMUS_REGISTRATION_WORKER_REFUSED", flush=True)
        raise SystemExit(1) from None
