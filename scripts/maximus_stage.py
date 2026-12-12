"""Pure initial version staging contract; never performs HTTP or logs secrets.

GA Workers Versions API accepts exact version inheritance and deploy=False.
Keep the legacy Durable Object migration untouched. This is intentionally a
strict profile; the real API response must satisfy it before any write.
"""
import base64
import binascii
import hashlib
import re
from maximus_deploy import WORKER, ID, require
from maximus_version_safety import INITIAL_VERSION, version_id, verify_single_module_version

INITIAL_DIGEST = "e1b5f0aabbcf45f758187ba05c4617943bc4745b09929cd800ba20b76d89eac8"
TOKEN = re.compile(r"[0-9]{5,20}:[A-Za-z0-9_-]{20,100}")
SECRET = re.compile(r"[A-Za-z0-9_-]{32,256}")


def bindings_by_name(result, enabled):
    require(isinstance(result, dict), "VERSION_METADATA_REQUIRED")
    bindings = result.get("bindings")
    require(isinstance(bindings, list), "BINDINGS_REQUIRED")
    named = {}
    for value in bindings:
        require(isinstance(value, dict) and isinstance(value.get("name"), str)
                and value["name"] not in named, "INVALID_BINDINGS")
        named[value["name"]] = value
    expected = {"DELIVERY", "MAXIMUS_ENABLED"}
    if enabled:
        expected |= {"MAXIMUS_BOT_TOKEN", "TELEGRAM_WEBHOOK_SECRET"}
    require(set(named) == expected, "UNEXPECTED_BINDINGS")
    flag = named["MAXIMUS_ENABLED"]
    require(flag.get("type") == "plain_text" and flag.get("text") == ("1" if enabled else "0"),
            "UNEXPECTED_ENABLED_STATE")
    if enabled:
        for name in ("MAXIMUS_BOT_TOKEN", "TELEGRAM_WEBHOOK_SECRET"):
            value = named[name]
            require(value.get("type") == "secret_text" and not value.get("text"),
                    "SECRET_BINDING_REQUIRED")
    do = named["DELIVERY"]
    namespace = do.get("namespace_id")
    require(do.get("type") == "durable_object_namespace"
            and do.get("class_name") == "MaximusDelivery"
            and do.get("script_name") in (None, WORKER)
            and not do.get("dispatch_namespace")
            and do.get("environment") in (None, "production")
            and isinstance(namespace, str) and ID.fullmatch(namespace) is not None,
            "EXACT_DO_NAMESPACE_REQUIRED")
    return namespace


def runtime_contract(result, *, initial):
    # The GA response may omit compatibility_flags when empty. No replay
    # of historical migration metadata; a staged version has no migration tag yet.
    require(result.get("compatibility_date") in ("2026-12-01", "2026-12-01T00:00:00Z")
            and result.get("compatibility_flags", []) == [],
            "UNREVIEWED_RUNTIME")
    require(result.get("migration_tag") in (("v1",) if initial else (None, "v1")),
            "UNREVIEWED_MIGRATION")
    require(not result.get("exports") and not result.get("containers"),
            "UNREVIEWED_DO_LIFECYCLE")
    # Reject non-default extra runtime configuration rather than dropping it
    # during cloning. Explicitly allow disabled cache and default placement.
    require(result.get("cache_options") in (None, {}, {"enabled": False},
              {"enabled": False, "cross_version_cache": False}),
            "UNREVIEWED_CACHE")
    require(result.get("placement") in (None, {}, {"mode": "off"}),
            "UNREVIEWED_PLACEMENT")
    require(not result.get("tail_consumers") and not result.get("logpush")
            and not result.get("assets") and not result.get("observability"),
            "UNREVIEWED_RUNTIME_SETTINGS")
    require(result.get("usage_model") in (None, "standard"), "UNREVIEWED_USAGE_MODEL")
    limits = result.get("limits")
    require(limits is None or (isinstance(limits, dict)
            and set(limits) <= {"cpu_ms", "subrequests"}
            and all(type(v) is int and v > 0 for v in limits.values())),
            "UNREVIEWED_LIMITS")
    return limits


def exact_module(result, expected_id, digest=INITIAL_DIGEST):
    require(isinstance(result, dict), "VERSION_METADATA_REQUIRED")
    modules = result.get("modules")
    require(isinstance(modules, list) and len(modules) == 1
            and isinstance(modules[0], dict), "EXACT_MODULE_SET_REQUIRED")
    module = modules[0]
    encoded = module.get("content_base64")
    require(isinstance(encoded, str) and len(encoded) <= 2_666_668,
            "INVALID_MODULE_BYTES")
    try:
        content = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        require(False, "INVALID_MODULE_BYTES")
    require(hashlib.sha256(content).hexdigest() == digest, "MODULE_CONTENT_MISMATCH")
    name = module.get("name")
    verify_single_module_version(result, expected_id, name, content)
    return {"name": name, "content_type": "application/javascript+module",
            "content_base64": encoded}


def staged_payload(initial, token, secret, *, digest=INITIAL_DIGEST):
    """Build a payload in memory. Never print or persist it."""
    require(isinstance(token, str) and TOKEN.fullmatch(token) is not None
            and isinstance(secret, str) and SECRET.fullmatch(secret) is not None,
            "INVALID_TELEGRAM_CREDENTIALS")
    require(initial.get("id") == INITIAL_VERSION, "INITIAL_VERSION_REQUIRED")
    bindings_by_name(initial, False)
    limits = runtime_contract(initial, initial=True)
    module = exact_module(initial, INITIAL_VERSION, digest)
    result = {
        "deploy": False,
        "main_module": module["name"],
        "modules": [module],
        "compatibility_date": "2026-12-01",
        "compatibility_flags": [],
        "usage_model": "standard",
        "bindings": [
            {"name": "DELIVERY", "type": "inherit", "version_id": INITIAL_VERSION},
            {"name": "MAXIMUS_ENABLED", "type": "plain_text", "text": "1"},
            {"name": "MAXIMUS_BOT_TOKEN", "type": "secret_text", "text": token},
            {"name": "TELEGRAM_WEBHOOK_SECRET", "type": "secret_text", "text": secret},
        ],
    }
    if limits is not None:
        result["limits"] = limits.copy()
    return result


def verify_staged(initial, target, target_id, *, digest=INITIAL_DIGEST):
    """Reject changed namespace/code, unexpected bindings or any new migration."""
    require(initial.get("id") == INITIAL_VERSION
            and version_id(target_id) != INITIAL_VERSION
            and target.get("id") == target_id, "EXACT_STAGED_VERSION_REQUIRED")
    require(not target.get("migrations"), "STAGED_MIGRATION_FORBIDDEN")
    require(bindings_by_name(initial, False) == bindings_by_name(target, True),
            "DO_NAMESPACE_CHANGED")
    require(runtime_contract(initial, initial=True) == runtime_contract(target, initial=False),
            "RUNTIME_LIMITS_CHANGED")
    require(exact_module(initial, INITIAL_VERSION, digest) ==
            exact_module(target, target_id, digest), "MODULE_CONTENT_MISMATCH")
    return True


def stage_once(read, create, active, token, secret, *, digest=INITIAL_DIGEST):
    """One injected create request only. No deployment, no retries.

    A real caller must check exact main, Telegram readiness, protected environment,
    approved URL and serialize all mutations. API errors require manual readback.
    """
    require(active() == INITIAL_VERSION, "ACTIVE_VERSION_CHANGED")
    path = "workers/" + WORKER + "/versions"
    initial = read(path + "/" + INITIAL_VERSION + "?include=modules").get("result")
    require(isinstance(initial, dict), "VERSION_METADATA_REQUIRED")
    payload = staged_payload(initial, token, secret, digest=digest)
    require(active() == INITIAL_VERSION, "ACTIVE_VERSION_CHANGED")
    try:
        created = create(path, payload)
    except Exception:
        require(False, "STAGE_WRITE_UNCERTAIN_READBACK_REQUIRED")
    # Only a UUID from the response is accepted, not its unverified settings.
    require(isinstance(created, dict) and isinstance(created.get("result"), dict),
            "STAGE_WRITE_UNCERTAIN_READBACK_REQUIRED")
    target_id = version_id(created["result"].get("id"))
    require(target_id != INITIAL_VERSION, "EXACT_STAGED_VERSION_REQUIRED")
    target = read(path + "/" + target_id + "?include=modules").get("result")
    require(isinstance(target, dict), "VERSION_METADATA_REQUIRED")
    verify_staged(initial, target, target_id, digest=digest)
    require(active() == INITIAL_VERSION, "ACTIVE_VERSION_CHANGED")
    return target_id
