"""GET-only recovery for the first ambiguous activation, never another deployment.

The failed run remains failed. Verify exact origin, deployment creation window,
both list and detail readbacks, staged source, namespace and synthetic probes.
No Telegram mutation or valid update.
"""
import argparse
import json
import os

from maximus_deploy import Cloudflare, Refuse, require, gate, exact_pass, WORKFLOWS
from maximus_activate import DEPLOYMENTS, verified_telegram_absent
from maximus_activation_entry import exact_inventory
from maximus_activation_transport import verify_enabled_state
from maximus_stage import INITIAL_DIGEST
from maximus_stage_recovery import stamp
from maximus_stage_transport import read_telegram_state
from maximus_recovered_provenance import RECOVERY_RECORD, verify_activation_provenance
from maximus_version_safety import version_id, verify_initial_source_context
from repository_maintenance import REPO, SHA, api, git

ORIGIN_SHA = "58202b62a34bc407ba7f5e9deedf454b0fbf715b"
ORIGIN_RUN = 49003617172
ORIGIN_JOB = 150726012990
ORIGIN_WORKFLOW = 451021560
ORIGIN_PATH = ".github/workflows/maximus-cloud-activation.yml"
ORIGIN_GATE_LOG = "2026-12-12T17:25:46.8113747Z"
ORIGIN_RESULT_LOG = "2026-12-12T17:26:04.9902357Z"
TARGET = RECOVERY_RECORD["target_id"]


def verify_failed_activation(main, *, request=api, command=git):
    require(isinstance(main, str) and SHA.fullmatch(main)
            and command("rev-parse", "HEAD") == main
            and request("branches/main").get("commit", {}).get("sha") == main, "MAIN_MOVED")
    require(ORIGIN_SHA in command("rev-list", "--first-parent", main).splitlines()
            and command("show", ORIGIN_SHA + ":VERSION") == "0.1.96",
            "ACTIVATION_SOURCE_NOT_IN_MAIN")
    tag = request("git/ref/tags/v0.1.96").get("object", {})
    require(tag.get("type") == "commit" and tag.get("sha") == ORIGIN_SHA,
            "EXACT_MICROVERSION_TAG_REQUIRED")
    for wf in WORKFLOWS:
        exact_pass(ORIGIN_SHA, wf, request)
    run = request("actions/runs/" + str(ORIGIN_RUN))
    require(isinstance(run, dict) and run.get("id") == ORIGIN_RUN
            and run.get("run_attempt") == 1 and run.get("workflow_id") == ORIGIN_WORKFLOW
            and run.get("path") == ORIGIN_PATH and run.get("event") == "workflow_dispatch"
            and run.get("head_branch") == "main" and run.get("head_sha") == ORIGIN_SHA
            and run.get("status") == "completed" and run.get("conclusion") == "failure"
            and (run.get("repository") or {}).get("full_name") == REPO
            and (run.get("head_repository") or {}).get("full_name") == REPO,
            "FAILED_ACTIVATION_RUN_MISMATCH")
    jobs = request("actions/runs/" + str(ORIGIN_RUN) + "/attempts/1/jobs", per_page=100)
    rows = jobs.get("jobs")
    require(jobs.get("total_count") == 2 and isinstance(rows, list) and len(rows) == 2
            and all(isinstance(j, dict) and j.get("run_id") == ORIGIN_RUN
                    and j.get("run_attempt") == 1 and j.get("head_sha") == ORIGIN_SHA
                    and j.get("status") == "completed" for j in rows)
            and {j.get("name") for j in rows} == {"gate", "activation"},
            "FAILED_ACTIVATION_JOBS_MISMATCH")
    by_name = {j["name"]: j for j in rows}
    job = by_name["activation"]
    require(by_name["gate"].get("conclusion") == "success"
            and job.get("id") == ORIGIN_JOB and job.get("conclusion") == "failure",
            "FAILED_ACTIVATION_JOBS_MISMATCH")
    steps = job.get("steps")
    require(isinstance(steps, list) and all(isinstance(s, dict) for s in steps)
            and len({s.get("name") for s in steps}) == len(steps),
            "FAILED_ACTIVATION_STEPS_MISMATCH")
    by_step = {s["name"]: s for s in steps}
    for name, conclusion in (
            ("Read-only Telegram readiness before activation", "success"),
            ("Inspect staged version without Telegram credentials", "skipped"),
            ("Activate exact staged version once", "failure"),
            ("Verify active version without bot token", "skipped"),
            ("Roll back to initial disabled version before webhook", "skipped")):
        step = by_step.get(name, {})
        require(step.get("status") == "completed" and step.get("conclusion") == conclusion,
                "FAILED_ACTIVATION_STEPS_MISMATCH")
    step = by_step["Activate exact staged version once"]
    started, completed = stamp(step.get("started_at")), stamp(step.get("completed_at"))
    require(started <= stamp(ORIGIN_GATE_LOG) <= stamp(ORIGIN_RESULT_LOG) <= completed,
            "FAILED_ACTIVATION_TIME_MISMATCH")
    require(request("branches/main").get("commit", {}).get("sha") == main, "MAIN_MOVED")
    return started, completed


def deployment_record(row, target, started, completed):
    require(isinstance(row, dict) and row.get("strategy") == "percentage"
            and row.get("source") == "api", "DEPLOYMENT_METADATA_MISMATCH")
    identifier = version_id(row.get("id"))
    versions = row.get("versions")
    require(isinstance(versions, list) and len(versions) == 1
            and isinstance(versions[0], dict) and versions[0].get("version_id") == target
            and type(versions[0].get("percentage")) in (int, float)
            and versions[0]["percentage"] == 100, "DEPLOYMENT_TARGET_MISMATCH")
    created = stamp(row.get("created_on"))
    require(started <= created <= completed, "DEPLOYMENT_OUTSIDE_FAILED_ACTIVATION")
    return identifier, created


def read_exact_deployment(read, target, started, completed):
    result = read(DEPLOYMENTS + "?per_page=1").get("result")
    require(isinstance(result, dict), "DEPLOYMENT_READBACK_REQUIRED")
    rows = result.get("deployments")
    require(isinstance(rows, list) and len(rows) >= 1, "DEPLOYMENT_READBACK_REQUIRED")
    identifier, created = deployment_record(rows[0], target, started, completed)
    detail = read(DEPLOYMENTS + "/" + identifier).get("result")
    require(deployment_record(detail, target, started, completed) == (identifier, created),
            "DEPLOYMENT_DETAIL_MISMATCH")
    return identifier, created


def recover_activation(read, telegram, recheck, target, main, secret, *,
                       origin=verify_failed_activation, provenance=verify_activation_provenance,
                       inventory=exact_inventory, verify=verify_enabled_state):
    require(version_id(target) == TARGET, "EXACT_RECOVERED_TARGET_REQUIRED")
    started, completed = origin(main)
    proof = provenance(target, main)
    require(isinstance(proof, dict) and proof.get("target") == target
            and proof.get("module_sha256") == INITIAL_DIGEST, "STAGING_EVIDENCE_MISMATCH")
    recheck()
    inventory(read, target)
    before = read_exact_deployment(read, target, started, completed)
    verified_telegram_absent(telegram())
    evidence = verify(read, target, secret, digest=INITIAL_DIGEST)
    expected = {"version": target, "module_sha256": INITIAL_DIGEST, "enabled": True,
                "bindings_verified": True, "namespace_verified": True,
                "unauthorized_status": 403, "authenticated_invalid_status": 400}
    require(isinstance(evidence, dict) and set(evidence) == set(expected)
            and all(type(evidence[k]) is type(v) and evidence[k] == v
                    for k, v in expected.items()), "WORKER_EVIDENCE_MISMATCH")
    verified_telegram_absent(telegram())
    inventory(read, target)
    require(read_exact_deployment(read, target, started, completed) == before,
            "DEPLOYMENT_CHANGED_DURING_RECOVERY")
    recheck()
    return {**expected, "deployment_id": before[0], "created_on": before[1].isoformat(),
            "failed_run": ORIGIN_RUN, "failed_job": ORIGIN_JOB,
            "status": "ACTIVE_READBACK_VERIFIED", "webhook_registered": False,
            "write_acknowledgement_verified": False}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected-sha", required=True)
    parser.add_argument("--target-version", required=True)
    args = parser.parse_args()
    gate(args.expected_sha)
    verify_initial_source_context(args.expected_sha)
    cf = Cloudflare(os.environ.get("CLOUDFLARE_ACCOUNT_ID", ""),
                    os.environ.get("CLOUDFLARE_API_TOKEN", ""))
    def recheck():
        require(api("branches/main").get("commit", {}).get("sha") == args.expected_sha, "MAIN_MOVED")
    result = recover_activation(cf.read,
        lambda: read_telegram_state(os.environ.get("MAXIMUS_BOT_TOKEN", ""), cf.opener),
        recheck, args.target_version, args.expected_sha,
        os.environ.get("TELEGRAM_WEBHOOK_SECRET", ""))
    print("MAXIMUS_ACTIVATION_RECOVERY", json.dumps(result, sort_keys=True), flush=True)


if __name__ == "__main__":
    try:
        main()
    except Refuse as exc:
        print("MAXIMUS_RECOVERY_REFUSED", str(exc), flush=True)
        raise SystemExit(1) from None
    except Exception:
        print("MAXIMUS_ACTIVATION_RECOVERY_UNEXPECTED_ERROR", flush=True)
        raise SystemExit(1) from None
