"""First-rollout rollback contract, before any Telegram webhook registration.

No executable workflow or automatic mutation. A trusted caller must verify
pinned staging/activation provenance and serialize all production changes.
Cloudflare may reject a rollback across secret changes: never use force.
"""
from maximus_deploy import WORKER, require, active_version, preflight
from maximus_activate import APPROVED_URL, DEPLOYMENTS, read_pair, deployment_ack, verified_telegram_absent
from maximus_activation_entry import exact_inventory
from maximus_stage import INITIAL_DIGEST
from maximus_stage_recovery import verify_exact_disabled
from maximus_version_safety import INITIAL_VERSION, version_id


def check_rollback_pair(read, target, digest=INITIAL_DIGEST):
    require(active_version(read) == target, "ACTIVE_VERSION_CHANGED")
    exact_inventory(read, target)
    read_pair(read, target, digest)
    route = read("scripts/" + WORKER + "/subdomain").get("result")
    require(isinstance(route, dict) and route.get("enabled") is True
            and route.get("previews_enabled") is False, "ROUTE_READBACK_REQUIRED")
    require(active_version(read) == target, "ACTIVE_VERSION_CHANGED")


def rollback_once(read, create, telegram, recheck, target, *,
                  digest=INITIAL_DIGEST, verify=verify_exact_disabled):
    """Only the first rollout, with no registered webhook.

    Does not require the enabled HTTP probe to pass: this is a recovery path
    for an unhealthy target. It does require the exact verified version pair.
    Once Telegram is registered this operation refuses; later live rollback
    needs a separate queue-preserving cutover procedure.
    """
    target = version_id(target)
    require(target != INITIAL_VERSION, "EXACT_STAGED_VERSION_REQUIRED")
    exists, url = preflight(read)
    require(exists and url + "/telegram" == APPROVED_URL, "APPROVED_WORKER_REQUIRED")
    check_rollback_pair(read, target, digest)
    verified_telegram_absent(telegram())
    recheck()
    check_rollback_pair(read, target, digest)
    verified_telegram_absent(telegram())
    recheck()
    require(active_version(read) == target, "ACTIVE_VERSION_CHANGED")
    payload = {"strategy": "percentage",
               "versions": [{"version_id": INITIAL_VERSION, "percentage": 100}]}
    acknowledged = None
    try:
        acknowledged = deployment_ack(create(DEPLOYMENTS, payload), INITIAL_VERSION)
    except Exception:
        pass
    try:
        current = active_version(read)
    except Exception:
        return {"status": "REVIEW", "reason": "ROLLBACK_READBACK_UNAVAILABLE", "write_attempted": True}
    if current != INITIAL_VERSION:
        return {"status": "REVIEW", "reason": "ROLLBACK_ACTIVE_VERSION_MISMATCH", "write_attempted": True}
    try:
        require(verify(read, url, digest=digest) == INITIAL_VERSION, "ACTIVE_VERSION_CHANGED")
        exact_inventory(read, target)
        read_pair(read, target, digest)
        verified_telegram_absent(telegram())
        require(active_version(read) == INITIAL_VERSION, "ACTIVE_VERSION_CHANGED")
        recheck()
    except Exception:
        return {"status": "REVIEW", "reason": "ROLLBACK_FINAL_READBACK_FAILED", "write_attempted": True}
    if acknowledged is None:
        return {"status": "REVIEW", "reason": "ROLLBACK_WRITE_UNCERTAIN",
                "write_attempted": True, "disabled_readback": True}
    return {"status": "ROLLED_BACK", "reason": "INITIAL_DISABLED_VERIFIED",
            "write_attempted": True, "version_id": INITIAL_VERSION, "deployment_id": acknowledged}
