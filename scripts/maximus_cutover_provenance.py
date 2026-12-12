"""Registration requires an exact, reviewed activation/rollback/reactivation trial.

The record is pinned from successful protected job logs, not from operator input
or a guessed deployment ID. The three historical writes are verified separately.
No Telegram or Cloudflare writes. No record means fail closed.
"""
from maximus_deploy import require, exact_pass, WORKFLOWS
from maximus_activate import DEPLOYMENTS
from maximus_stage import INITIAL_DIGEST
from maximus_stage_recovery import stamp
from maximus_version_safety import INITIAL_VERSION, version_id
from maximus_recovered_provenance import RECOVERY_RECORD, verify_activation_provenance
from maximus_staging_provenance import positive_id
from repository_maintenance import REPO, SHA, api, git

TRIAL_SHA = "58202b62a34bc407ba7f5e9deedf454b0fbf715b"
TRIAL_WORKFLOW = 451021560
TRIAL_PATH = ".github/workflows/maximus-cloud-activation.yml"
TRIAL_RECORD = None  # Populate only after reviewing all three actual job logs.

OPERATIONS = ("activate", "rollback-before-webhook", "activate")
STEP_NAMES = {
    "activate": "Activate exact staged version once",
    "rollback-before-webhook": "Roll back to initial disabled version before webhook",
}
ALL_STEPS = (
    "Read-only Telegram readiness before activation",
    "Inspect staged version without Telegram credentials",
    STEP_NAMES["activate"],
    "Verify active version without bot token",
    STEP_NAMES["rollback-before-webhook"],
)


def verify_trial_run(record, operation, expected_version, request):
    require(isinstance(record, dict) and set(record) == {
        "run_id", "attempt", "job_id", "deployment_id", "version_id"},
        "TRIAL_RUN_RECORD_REQUIRED")
    run_id, attempt, job_id = (record[k] for k in ("run_id", "attempt", "job_id"))
    require(all(positive_id(v) for v in (run_id, attempt, job_id))
            and record["version_id"] == expected_version, "TRIAL_RECORD_MISMATCH")
    deployment_id = version_id(record["deployment_id"])
    run = request("actions/runs/" + str(run_id))
    require(isinstance(run, dict) and run.get("id") == run_id
            and run.get("run_attempt") == attempt and run.get("workflow_id") == TRIAL_WORKFLOW
            and run.get("path") == TRIAL_PATH and run.get("event") == "workflow_dispatch"
            and run.get("head_branch") == "main" and run.get("head_sha") == TRIAL_SHA
            and run.get("status") == "completed" and run.get("conclusion") == "success"
            and (run.get("repository") or {}).get("full_name") == REPO
            and (run.get("head_repository") or {}).get("full_name") == REPO,
            "TRIAL_RUN_NOT_VERIFIED")
    jobs = request("actions/runs/" + str(run_id) + "/attempts/" + str(attempt) + "/jobs", per_page=100)
    rows = jobs.get("jobs")
    require(jobs.get("total_count") == 2 and isinstance(rows, list) and len(rows) == 2
            and all(isinstance(j, dict) and j.get("run_id") == run_id
                    and j.get("run_attempt") == attempt and j.get("head_sha") == TRIAL_SHA
                    and j.get("status") == "completed" and j.get("conclusion") == "success"
                    for j in rows)
            and {j.get("name") for j in rows} == {"gate", "activation"}, "TRIAL_JOBS_NOT_VERIFIED")
    job = next(j for j in rows if j["name"] == "activation")
    require(job.get("id") == job_id, "TRIAL_JOB_ID_MISMATCH")
    steps = job.get("steps")
    require(isinstance(steps, list) and all(isinstance(s, dict) for s in steps)
            and len({s.get("name") for s in steps}) == len(steps), "TRIAL_STEPS_NOT_VERIFIED")
    by_name = {s["name"]: s for s in steps}
    for name in ALL_STEPS:
        success = (name == STEP_NAMES[operation] or
                   (operation == "activate" and name == ALL_STEPS[0]))
        step = by_name.get(name, {})
        require(step.get("status") == "completed"
                and step.get("conclusion") == ("success" if success else "skipped"),
                "TRIAL_OPERATION_NOT_VERIFIED")
    step = by_name[STEP_NAMES[operation]]
    started, completed = stamp(step.get("started_at")), stamp(step.get("completed_at"))
    require(started <= completed, "TRIAL_STEP_TIME_INVALID")
    return started, completed, deployment_id


def verify_cutover_provenance(target, main, *, record=TRIAL_RECORD, request=api, command=git,
                              provenance=verify_activation_provenance):
    target = version_id(target)
    require(target == RECOVERY_RECORD["target_id"] and isinstance(main, str)
            and SHA.fullmatch(main), "EXACT_TARGET_AND_MAIN_REQUIRED")
    require(isinstance(record, dict) and set(record) == {"source_sha", "target_id", "digest", "runs"}
            and record["source_sha"] == TRIAL_SHA and record["target_id"] == target
            and record["digest"] == INITIAL_DIGEST, "TRIAL_EVIDENCE_REQUIRED")
    runs = record["runs"]
    require(isinstance(runs, list) and len(runs) == 3, "TRIAL_EVIDENCE_REQUIRED")
    require(command("rev-parse", "HEAD") == main
            and request("branches/main").get("commit", {}).get("sha") == main, "MAIN_MOVED")
    require(TRIAL_SHA in command("rev-list", "--first-parent", main).splitlines()
            and command("show", TRIAL_SHA + ":VERSION") == "0.1.96", "TRIAL_SOURCE_NOT_IN_MAIN")
    tag = request("git/ref/tags/v0.1.96").get("object", {})
    require(tag.get("type") == "commit" and tag.get("sha") == TRIAL_SHA,
            "EXACT_MICROVERSION_TAG_REQUIRED")
    evidence = provenance(target, main)
    require(evidence.get("target") == target and evidence.get("module_sha256") == INITIAL_DIGEST,
            "TRIAL_STAGING_PROVENANCE_MISMATCH")
    for wf in WORKFLOWS:
        exact_pass(TRIAL_SHA, wf, request)
    verified = [verify_trial_run(row, operation, version, request)
                for row, operation, version in zip(runs, OPERATIONS, (target, INITIAL_VERSION, target))]
    require(len({row["run_id"] for row in runs}) == 3
            and len({row["job_id"] for row in runs}) == 3
            and len({row[2] for row in verified}) == 3
            and verified[0][1] <= verified[1][0] and verified[1][1] <= verified[2][0],
            "TRIAL_SEQUENCE_MISMATCH")
    require(request("branches/main").get("commit", {}).get("sha") == main, "MAIN_MOVED")
    return {"target": target, "module_sha256": INITIAL_DIGEST,
            "deployment_id": verified[-1][2], "trial_verified": True}


def verify_trial_deployment(read, target, deployment_id):
    """Tie the exact current 100% deployment to the reviewed reactivation."""
    target, deployment_id = version_id(target), version_id(deployment_id)
    result = read(DEPLOYMENTS + "?per_page=1").get("result")
    require(isinstance(result, dict), "DEPLOYMENT_READBACK_REQUIRED")
    deployments = result.get("deployments")
    require(isinstance(deployments, list) and bool(deployments)
            and isinstance(deployments[0], dict), "DEPLOYMENT_READBACK_REQUIRED")
    current = deployments[0]
    versions = current.get("versions")
    require(current.get("id") == deployment_id and isinstance(versions, list)
            and len(versions) == 1 and isinstance(versions[0], dict)
            and versions[0].get("version_id") == target
            and versions[0].get("percentage") == 100, "TRIAL_DEPLOYMENT_CHANGED")
    return True


def verify_registration_worker(read, target, main, secret, *, request=api,
                               provenance=verify_cutover_provenance,
                               inventory=None, verify=None):
    """Read-only bridge for the future protected cutover caller.

    Revalidate pinned trial history, exact inventory and deployment ID around
    every enabled-state probe. No valid update, no Cloudflare or Telegram write.
    The caller must invoke this again before and after registration.
    """
    from maximus_activation_entry import exact_inventory
    from maximus_activation_transport import verify_enabled_state
    target = version_id(target)
    require(target == RECOVERY_RECORD["target_id"] and isinstance(main, str)
            and SHA.fullmatch(main), "EXACT_TARGET_AND_MAIN_REQUIRED")
    inventory = exact_inventory if inventory is None else inventory
    verify = verify_enabled_state if verify is None else verify
    trial = provenance(target, main)
    require(isinstance(trial, dict) and trial.get("trial_verified") is True
            and trial.get("target") == target
            and trial.get("module_sha256") == INITIAL_DIGEST,
            "TRIAL_EVIDENCE_REQUIRED")
    deployment_id = version_id(trial.get("deployment_id"))
    def boundary():
        require(request("branches/main").get("commit", {}).get("sha") == main,
                "MAIN_MOVED")
        inventory(read, target)
        verify_trial_deployment(read, target, deployment_id)
    boundary()
    evidence = verify(read, target, secret, digest=INITIAL_DIGEST)
    expected = {"version": target, "module_sha256": INITIAL_DIGEST,
                "enabled": True, "bindings_verified": True,
                "namespace_verified": True, "unauthorized_status": 403,
                "authenticated_invalid_status": 400}
    require(isinstance(evidence, dict) and set(evidence) == set(expected)
            and all(type(evidence[k]) is type(v) and evidence[k] == v
                    for k, v in expected.items()), "WORKER_EVIDENCE_MISMATCH")
    boundary()
    return expected
