"""Strict activation of an already staged MAXIMUS version.

All I/O is injected. No production entrypoint, no implicit retries, no force,
no secret in logs, and no Telegram mutation. Registration is a later action.
"""
from maximus_deploy import WORKER, require, active_version
from maximus_stage import INITIAL_DIGEST, verify_staged
from maximus_version_safety import INITIAL_VERSION, version_id

VERSIONS = "workers/" + WORKER + "/versions/"
DEPLOYMENTS = "scripts/" + WORKER + "/deployments"
APPROVED_URL = "https://maximus-21percent.malyshev-lex.workers.dev/telegram"


def read_pair(read, target_id, digest=INITIAL_DIGEST):
    initial = read(VERSIONS + INITIAL_VERSION + "?include=modules").get("result")
    target = read(VERSIONS + target_id + "?include=modules").get("result")
    require(isinstance(initial, dict) and isinstance(target, dict),
            "VERSION_METADATA_REQUIRED")
    verify_staged(initial, target, target_id, digest=digest)
    return True


def verified_telegram_absent(info):
    require(isinstance(info, dict) and info.get("identity") is True
            and info.get("url") == "" and info.get("has_custom_certificate") is False
            and type(info.get("pending_update_count")) is int
            and info["pending_update_count"] >= 0, "TELEGRAM_NOT_READY")


def deployment_ack(response, target_id):
    require(isinstance(response, dict) and response.get("success") is True,
            "DEPLOY_WRITE_UNCERTAIN_READBACK_REQUIRED")
    result = response.get("result")
    require(isinstance(result, dict) and result.get("strategy") == "percentage",
            "DEPLOY_WRITE_UNCERTAIN_READBACK_REQUIRED")
    deployment_id = version_id(result.get("id"))
    require(result.get("versions") == [{"version_id": target_id, "percentage": 100}],
            "DEPLOY_WRITE_UNCERTAIN_READBACK_REQUIRED")
    return deployment_id


def activate_once(read, create_deployment, read_telegram, probe, target_id,
                  *, digest=INITIAL_DIGEST):
    """First traffic switch from the known disabled initial UUID.

    The caller must independently verify exact main and successful readiness,
    persistent secret, approved URL, staging provenance and serialization.
    The probe adapter must use only invalid synthetic updates. No webhook
    registration is attempted here; activation is not delivery acceptance.
    """
    target_id = version_id(target_id)
    require(target_id != INITIAL_VERSION, "EXACT_STAGED_VERSION_REQUIRED")
    require(active_version(read) == INITIAL_VERSION, "ACTIVE_VERSION_CHANGED")
    read_pair(read, target_id, digest)
    verified_telegram_absent(read_telegram())
    require(active_version(read) == INITIAL_VERSION, "ACTIVE_VERSION_CHANGED")
    # Only an exact 100% deployment; never include force or use a tag/latest.
    payload = {"strategy": "percentage",
               "versions": [{"version_id": target_id, "percentage": 100}]}
    acknowledged = None
    try:
        acknowledged = deployment_ack(create_deployment(DEPLOYMENTS, payload), target_id)
    except Exception:
        # Even if the request raised or returned malformed data, it might
        # have succeeded. Independently read state, never issue a second write.
        pass
    try:
        current = active_version(read)
    except Exception:
        return {"status": "REVIEW", "reason": "DEPLOY_READBACK_UNAVAILABLE",
                "write_attempted": True}
    if current != target_id:
        return {"status": "REVIEW", "reason": "DEPLOY_ACTIVE_VERSION_MISMATCH",
                "write_attempted": True}
    if acknowledged is None:
        return {"status": "REVIEW", "reason": "DEPLOY_WRITE_UNCERTAIN",
                "write_attempted": True}
    try:
        read_pair(read, target_id, digest)
        verified_telegram_absent(read_telegram())
        require(active_version(read) == target_id, "ACTIVE_VERSION_CHANGED")
        evidence = probe(APPROVED_URL)
        require(isinstance(evidence, dict) and evidence.get("unauthorized") == 403
                and evidence.get("authenticated_invalid") == 400
                and evidence.get("exact_body_no_store") is True,
                "ENABLED_PROBE_FAILED")
        require(active_version(read) == target_id, "ACTIVE_VERSION_CHANGED")
    except Exception:
        return {"status": "REVIEW", "reason": "ENABLED_READBACK_FAILED",
                "write_attempted": True}
    return {"status": "ACTIVE", "reason": "WEBHOOK_NOT_REGISTERED",
            "write_attempted": True, "version_id": target_id,
            "deployment_id": acknowledged}
