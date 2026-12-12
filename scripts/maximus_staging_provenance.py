"""Read-only proof of a manually reviewed, exact staging run.

The pinned record is created only after the actual protected job log has been
reviewed: MAXIMUS_STAGED_VERSION_PASS <sha> <initial UUID> <target UUID> <digest>.
GitHub metadata alone cannot prove the UUID; the reviewed record is mandatory.
No mutation, no secrets and no arbitrary log download.
"""
from maximus_deploy import require, exact_pass, WORKFLOWS
from maximus_stage import INITIAL_DIGEST
from maximus_version_safety import INITIAL_VERSION, version_id
from repository_maintenance import REPO, SHA, VERSION, api, git

STAGING_WORKFLOW = 450996538
STAGING_PATH = ".github/workflows/maximus-cloud-staging.yml"
RECORD = None  # Fail closed until the actual staging log has been reviewed.


def positive_id(value):
    return type(value) is int and value > 0


def verify_staging_provenance(target, main, *, record=RECORD, request=api, command=git):
    target = version_id(target)
    require(target != INITIAL_VERSION and isinstance(main, str)
            and SHA.fullmatch(main) is not None, "EXACT_TARGET_AND_MAIN_REQUIRED")
    require(isinstance(record, dict) and set(record) == {"source_sha", "run_id", "attempt",
            "job_id", "initial_id", "target_id", "digest"}, "STAGING_EVIDENCE_REQUIRED")
    source = record["source_sha"]
    run_id, attempt, job_id = (record[k] for k in ("run_id", "attempt", "job_id"))
    require(isinstance(source, str) and SHA.fullmatch(source) is not None
            and all(positive_id(v) for v in (run_id, attempt, job_id))
            and record["initial_id"] == INITIAL_VERSION and record["target_id"] == target
            and record["digest"] == INITIAL_DIGEST, "STAGING_EVIDENCE_MISMATCH")
    require(command("rev-parse", "HEAD") == main
            and request("branches/main").get("commit", {}).get("sha") == main,
            "MAIN_MOVED")
    require(source in command("rev-list", "--first-parent", main).splitlines(),
            "STAGING_SOURCE_NOT_IN_MAIN")
    version = command("show", source + ":VERSION")
    require(VERSION.fullmatch(version) is not None, "INVALID_VERSION")
    tag = request("git/ref/tags/v" + version).get("object", {})
    require(tag.get("type") == "commit" and tag.get("sha") == source,
            "EXACT_MICROVERSION_TAG_REQUIRED")
    for wf in WORKFLOWS:
        exact_pass(source, wf, request)
    run = request("actions/runs/" + str(run_id))
    require(isinstance(run, dict) and run.get("id") == run_id
            and run.get("run_attempt") == attempt and run.get("workflow_id") == STAGING_WORKFLOW
            and run.get("path") == STAGING_PATH and run.get("event") == "workflow_dispatch"
            and run.get("head_branch") == "main" and run.get("head_sha") == source
            and run.get("status") == "completed" and run.get("conclusion") == "success"
            and (run.get("repository") or {}).get("full_name") == REPO
            and (run.get("head_repository") or {}).get("full_name") == REPO,
            "STAGING_RUN_NOT_VERIFIED")
    jobs = request("actions/runs/" + str(run_id) + "/attempts/" + str(attempt) + "/jobs",
                   per_page=100)
    rows = jobs.get("jobs")
    require(jobs.get("total_count") == 2 and isinstance(rows, list) and len(rows) == 2
            and all(isinstance(j, dict) for j in rows), "STAGING_JOBS_NOT_VERIFIED")
    require({j.get("name") for j in rows} == {"gate", "staging"}
            and all(j.get("run_id") == run_id and j.get("run_attempt") == attempt
                    and j.get("head_sha") == source and j.get("status") == "completed"
                    and j.get("conclusion") == "success" for j in rows),
            "STAGING_JOBS_NOT_VERIFIED")
    stage = next(j for j in rows if j["name"] == "staging")
    require(stage.get("id") == job_id, "STAGING_JOB_ID_MISMATCH")
    steps = stage.get("steps")
    require(isinstance(steps, list) and all(isinstance(s, dict) for s in steps)
            and len({s.get("name") for s in steps}) == len(steps),
            "STAGING_STEPS_NOT_VERIFIED")
    by_name = {s.get("name"): s for s in steps}
    for name, conclusion in (("Read-only Telegram readiness before staging", "success"),
                             ("Inspect exact disabled version without Telegram credentials", "skipped"),
                             ("Create one inactive version without deploying", "success")):
        step = by_name.get(name, {})
        require(step.get("status") == "completed" and step.get("conclusion") == conclusion,
                "STAGING_OPERATION_NOT_VERIFIED")
    require(request("branches/main").get("commit", {}).get("sha") == main, "MAIN_MOVED")
    return {"target": target, "source_sha": source, "run_id": run_id, "job_id": job_id,
            "attempt": attempt, "module_sha256": INITIAL_DIGEST}
