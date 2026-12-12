"""Read-only recovery after the initial stage's final legacy settings check.

Cloudflare versions and deployments are separate. Never infer traffic from
unversioned script settings. Never repeat the original create operation.
"""
import argparse
import os
import time
from datetime import datetime
from maximus_deploy import (Cloudflare, WORKER, require, Refuse, gate, preflight,
                            active_version, public_probe, PROBES)
from maximus_stage import INITIAL_DIGEST, bindings_by_name, runtime_contract, exact_module, verify_staged
from maximus_version_safety import INITIAL_VERSION, version_id, verify_initial_source_context
from maximus_activate import APPROVED_URL, VERSIONS
from repository_maintenance import REPO, api, git

STAGE_SHA = "7f75807e90e2a91b05327abaad84bfdb3d6b1a5f"
STAGE_RUN = 48963970523
STAGE_JOB = 150599493978
STAGE_START = "2026-12-12T10:36:02Z"
STAGE_END = "2026-12-12T10:36:16Z"
STAGE_WORKFLOW = 450996538
STAGE_PATH = ".github/workflows/maximus-cloud-staging.yml"


def stamp(value):
    require(isinstance(value, str) and len(value) <= 64, "VERSION_CREATION_TIME_REQUIRED")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        require(result.tzinfo is not None, "VERSION_CREATION_TIME_REQUIRED")
        return result
    except ValueError:
        raise Refuse("VERSION_CREATION_TIME_REQUIRED") from None


def verify_failed_origin(main, request=api, command=git):
    require(STAGE_SHA in command("rev-list", "--first-parent", main).splitlines()
            and command("show", STAGE_SHA + ":VERSION") == "0.1.94",
            "STAGE_SOURCE_NOT_IN_MAIN")
    tag = request("git/ref/tags/v0.1.94").get("object", {})
    require(tag.get("type") == "commit" and tag.get("sha") == STAGE_SHA, "EXACT_STAGE_TAG_REQUIRED")
    run = request("actions/runs/" + str(STAGE_RUN))
    require(run.get("id") == STAGE_RUN and run.get("run_attempt") == 1
            and run.get("workflow_id") == STAGE_WORKFLOW and run.get("path") == STAGE_PATH
            and run.get("head_sha") == STAGE_SHA and run.get("head_branch") == "main"
            and run.get("event") == "workflow_dispatch" and run.get("status") == "completed"
            and run.get("conclusion") == "failure"
            and (run.get("repository") or {}).get("full_name") == REPO
            and (run.get("head_repository") or {}).get("full_name") == REPO,
            "FAILED_STAGE_RUN_MISMATCH")
    jobs = request("actions/runs/" + str(STAGE_RUN) + "/attempts/1/jobs", per_page=100)
    rows = jobs.get("jobs")
    require(jobs.get("total_count") == 2 and isinstance(rows, list) and len(rows) == 2
            and all(isinstance(j, dict) and j.get("run_id") == STAGE_RUN
                    and j.get("run_attempt") == 1 and j.get("head_sha") == STAGE_SHA
                    and j.get("status") == "completed" for j in rows)
            and {j.get("name") for j in rows} == {"gate", "staging"},
            "FAILED_STAGE_JOBS_MISMATCH")
    by_name = {j["name"]: j for j in rows}
    require(by_name["gate"].get("conclusion") == "success"
            and by_name["staging"].get("id") == STAGE_JOB
            and by_name["staging"].get("conclusion") == "failure", "FAILED_STAGE_JOBS_MISMATCH")
    steps = by_name["staging"].get("steps", [])
    require(isinstance(steps, list) and all(isinstance(s, dict) for s in steps)
            and len({s.get("name") for s in steps}) == len(steps), "FAILED_STAGE_STEPS_MISMATCH")
    by_step = {s["name"]: s for s in steps}
    for name, conclusion in (("Read-only Telegram readiness before staging", "success"),
                             ("Inspect exact disabled version without Telegram credentials", "skipped"),
                             ("Create one inactive version without deploying", "failure")):
        step = by_step.get(name, {})
        require(step.get("status") == "completed" and step.get("conclusion") == conclusion,
                "FAILED_STAGE_STEPS_MISMATCH")
    failed = by_step["Create one inactive version without deploying"]
    require(failed.get("started_at") == STAGE_START and failed.get("completed_at") == STAGE_END,
            "FAILED_STAGE_TIME_MISMATCH")


def version_disabled_state(read, *, digest=INITIAL_DIGEST):
    require(active_version(read) == INITIAL_VERSION, "ACTIVE_VERSION_CHANGED")
    initial = read(VERSIONS + INITIAL_VERSION + "?include=modules").get("result")
    require(isinstance(initial, dict) and initial.get("id") == INITIAL_VERSION,
            "INITIAL_VERSION_REQUIRED")
    bindings_by_name(initial, False)
    runtime_contract(initial, initial=True)
    exact_module(initial, INITIAL_VERSION, digest)
    route = read("scripts/" + WORKER + "/subdomain").get("result")
    require(isinstance(route, dict) and route.get("enabled") is True
            and route.get("previews_enabled") is False, "ROUTE_READBACK_REQUIRED")
    require(active_version(read) == INITIAL_VERSION, "ACTIVE_VERSION_CHANGED")
    return INITIAL_VERSION


def verify_exact_disabled(read, url, *, digest=INITIAL_DIGEST, probe=public_probe, sleep=time.sleep):
    require(url + "/telegram" == APPROVED_URL, "APPROVED_WORKER_REQUIRED")
    for attempt in range(3):
        version_disabled_state(read, digest=digest)
        results = [probe(url, *case) for case in PROBES]
        version_disabled_state(read, digest=digest)
        if all(results):
            return INITIAL_VERSION
        if attempt < 2:
            sleep(5 * (attempt + 1))
    raise Refuse("DISABLED_PUBLIC_PROBES_FAILED")


def recovered_target(read):
    data = read(VERSIONS.rstrip("/") + "?page=1&per_page=20")
    rows, info = data.get("result"), data.get("result_info")
    require(isinstance(rows, list) and len(rows) == 2 and isinstance(info, dict)
            and info.get("page") == 1 and info.get("total_count") == 2
            and all(isinstance(row, dict) for row in rows), "EXACT_RECOVERY_INVENTORY_REQUIRED")
    by_id = {version_id(row.get("id")): row for row in rows}
    require(len(by_id) == 2 and INITIAL_VERSION in by_id, "EXACT_RECOVERY_INVENTORY_REQUIRED")
    target = next(key for key in by_id if key != INITIAL_VERSION)
    created = stamp(by_id[target].get("created_on"))
    require(stamp(STAGE_START) <= created <= stamp(STAGE_END),
            "VERSION_NOT_CREATED_DURING_STAGE")
    return target, created


def recover_staged(read, *, digest=INITIAL_DIGEST, probe=public_probe, sleep=time.sleep):
    exists, url = preflight(read)
    require(exists and url + "/telegram" == APPROVED_URL, "APPROVED_WORKER_REQUIRED")
    version_disabled_state(read, digest=digest)
    target, created = recovered_target(read)
    initial = read(VERSIONS + INITIAL_VERSION + "?include=modules").get("result")
    staged = read(VERSIONS + target + "?include=modules").get("result")
    require(isinstance(initial, dict) and isinstance(staged, dict), "VERSION_METADATA_REQUIRED")
    require(stamp(staged.get("created_on")) == created, "VERSION_CREATION_TIME_MISMATCH")
    verify_staged(initial, staged, target, digest=digest)
    # Legacy settings are treated as a supplementary latest-version check only.
    # This is not the active version's configuration. Exact active UUID + public
    # responses establish what is serving traffic.
    settings = read("scripts/" + WORKER + "/settings").get("result")
    require(bindings_by_name(settings, True) == bindings_by_name(initial, False),
            "LATEST_NAMESPACE_MISMATCH")
    verify_exact_disabled(read, url, digest=digest, probe=probe, sleep=sleep)
    require(recovered_target(read) == (target, created), "RECOVERY_INVENTORY_CHANGED")
    require(active_version(read) == INITIAL_VERSION, "ACTIVE_VERSION_CHANGED")
    return {"target": target, "initial": INITIAL_VERSION, "digest": digest,
            "created": created.isoformat(), "failed_stage_run": STAGE_RUN,
            "failed_stage_job": STAGE_JOB}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected-sha", required=True)
    args = parser.parse_args()
    gate(args.expected_sha)
    verify_initial_source_context(args.expected_sha)
    verify_failed_origin(args.expected_sha)
    cf = Cloudflare(os.environ.get("CLOUDFLARE_ACCOUNT_ID", ""),
                    os.environ.get("CLOUDFLARE_API_TOKEN", ""))
    result = recover_staged(cf.read)
    require(api("branches/main").get("commit", {}).get("sha") == args.expected_sha, "MAIN_MOVED")
    print("MAXIMUS_RECOVERED_STAGE_PASS", args.expected_sha, result["initial"],
          result["target"], result["digest"], result["created"], STAGE_RUN, STAGE_JOB, flush=True)


if __name__ == "__main__":
    try:
        main()
    except Refuse as exc:
        print("MAXIMUS_REFUSED", str(exc), flush=True)
        raise SystemExit(1) from None
    except Exception:
        print("MAXIMUS_RECOVERY_UNEXPECTED_ERROR", flush=True)
        raise SystemExit(1) from None
