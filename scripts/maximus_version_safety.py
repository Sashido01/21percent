"""Read-only compatibility screen for disabled MAXIMUS versions.

Not a deployment authorization or proof of provenance. Never reads secret values,
writes Cloudflare state, changes traffic, or touches the Durable Object database.
Only supports the initial, disabled, legacy-migration contract.
"""
import base64
import binascii
import hashlib

from maximus_deploy import ID, UUID, WORKER, active_version, require, exact_pass, WORKFLOWS
from repository_maintenance import SHA, VERSION, api, git


def object_value(value):
    require(isinstance(value, dict), "VERSION_METADATA_REQUIRED")
    return value


def version_id(value):
    require(isinstance(value, str) and UUID.fullmatch(value) is not None,
            "EXACT_VERSION_ID_REQUIRED")
    return value


def disabled_version_contract(result, expected_id):
    """Normalize documented legacy version metadata; refuse missing evidence."""
    result = object_value(result)
    require(result.get("id") == version_id(expected_id), "VERSION_ID_MISMATCH")
    resources = object_value(result.get("resources"))
    runtime = object_value(resources.get("script_runtime"))
    require(runtime.get("compatibility_date") == "2026-12-01"
            and runtime.get("compatibility_flags", []) == [],
            "UNREVIEWED_RUNTIME")
    require(runtime.get("migration_tag") == "v1"
            and runtime.get("exports", {}) == {}, "UNREVIEWED_DO_LIFECYCLE")
    bindings = resources.get("bindings")
    require(isinstance(bindings, list) and len(bindings) == 2,
            "UNREVIEWED_BINDINGS")
    by_name = {}
    for value in bindings:
        binding = object_value(value)
        name = binding.get("name")
        require(isinstance(name, str) and name not in by_name,
                "UNREVIEWED_BINDINGS")
        by_name[name] = binding
    require(set(by_name) == {"DELIVERY", "MAXIMUS_ENABLED"},
            "UNREVIEWED_BINDINGS")
    enabled = by_name["MAXIMUS_ENABLED"]
    require(enabled.get("type") == "plain_text" and enabled.get("text") == "0",
            "DISABLED_VERSION_REQUIRED")
    delivery = by_name["DELIVERY"]
    namespace = delivery.get("namespace_id")
    require(delivery.get("type") == "durable_object_namespace"
            and delivery.get("class_name") == "MaximusDelivery"
            and delivery.get("script_name") in (None, WORKER)
            and not delivery.get("dispatch_namespace")
            and delivery.get("environment") in (None, "production")
            and isinstance(namespace, str) and ID.fullmatch(namespace) is not None,
            "EXACT_DO_NAMESPACE_REQUIRED")
    # Only non-secret metadata leaves this function.
    return (namespace, runtime.get("limits"), runtime.get("usage_model"))


def screen_disabled_pair(read, current_id, target_id):
    """GET-only screen, with active version checks on both sides of the read.
    
    A passing result means metadata matches. A later write additionally needs
    independently proven Git/CI provenance, retained version eligibility, a
    reviewed unchanged data schema, and an immediate active-version recheck.
    """
    current_id = version_id(current_id)
    target_id = version_id(target_id)
    require(current_id != target_id, "DISTINCT_VERSIONS_REQUIRED")
    require(active_version(read) == current_id, "ACTIVE_VERSION_CHANGED")
    path = "scripts/" + WORKER + "/versions/"
    current = disabled_version_contract(read(path + current_id).get("result"), current_id)
    target = disabled_version_contract(read(path + target_id).get("result"), target_id)
    require(current == target, "VERSION_CONTRACT_CHANGED")
    require(active_version(read) == current_id, "ACTIVE_VERSION_CHANGED")
    return True


# Conservative initial rollout: any change to the storage or transport code,
# Worker configuration, or toolchain requires a separate compatibility review.
# Registry and portal content may change; a passing result is NOT proof that
# a Cloudflare UUID was produced from the given Git commit.
PROTECTED_SOURCE = (
    "wrangler.jsonc",
    "bot/cloudflare-worker.mjs",
    "bot/delivery-ledger.mjs",
    "bot/webhook-core.mjs",
    "bot/command-core.mjs",
    "package.json",
    "package-lock.json",
)


def source_snapshot(commit, command=git):
    require(isinstance(commit, str) and SHA.fullmatch(commit) is not None,
            "EXACT_SOURCE_SHA_REQUIRED")
    snapshot = {}
    for path in PROTECTED_SOURCE:
        row = command("ls-tree", commit, "--", path)
        prefix, separator, name = row.partition("\t")
        fields = prefix.split()
        require(separator == "\t" and name == path and len(fields) == 3
                and fields[0] == "100644" and fields[1] == "blob"
                and SHA.fullmatch(fields[2]) is not None,
                "PROTECTED_SOURCE_MISSING_OR_NOT_REGULAR")
        snapshot[path] = fields[2]
    return snapshot


def screen_source_pair(current_sha, target_sha, trusted_main_sha,
                       command=git, request=api):
    """Read-only check of two exact historical releases of the same main.

    The caller must separately establish the Cloudflare UUID -> Git SHA mapping
    from a trusted deploy/readback record. An annotation alone is insufficient.
    """
    for sha in (current_sha, target_sha, trusted_main_sha):
        require(isinstance(sha, str) and SHA.fullmatch(sha) is not None,
                "EXACT_SOURCE_SHA_REQUIRED")
    require(current_sha != target_sha, "DISTINCT_SOURCE_RELEASES_REQUIRED")
    require(command("rev-parse", "HEAD") == trusted_main_sha
            and request("branches/main").get("commit", {}).get("sha") == trusted_main_sha,
            "MAIN_MOVED")
    history = set(command("rev-list", "--first-parent", trusted_main_sha).splitlines())
    for sha in (current_sha, target_sha):
        require(sha in history, "SOURCE_NOT_IN_MAIN_HISTORY")
        version = command("show", sha + ":VERSION")
        require(VERSION.fullmatch(version) is not None, "INVALID_VERSION")
        tag = request("git/ref/tags/v" + version).get("object", {})
        require(tag.get("type") == "commit" and tag.get("sha") == sha,
                "EXACT_MICROVERSION_TAG_REQUIRED")
        for workflow in WORKFLOWS:
            exact_pass(sha, workflow, request)
    require(source_snapshot(current_sha, command) == source_snapshot(target_sha, command),
            "PROTECTED_SOURCE_CHANGED")
    require(request("branches/main").get("commit", {}).get("sha") == trusted_main_sha,
            "MAIN_MOVED")
    return True


# Exact module evidence from the current GA Workers Versions API.
# Source maps are deliberately excluded; Cloudflare may normalize them.
# Expected bytes must be obtained independently from the reviewed build.
# No source, secret, or API response is logged.
MAX_MODULE_BYTES = 2_000_000


def module_digest(content):
    require(isinstance(content, bytes) and 0 < len(content) <= MAX_MODULE_BYTES,
            "INVALID_MODULE_BYTES")
    return hashlib.sha256(content).hexdigest()


def verify_single_module_version(result, expected_id, module_name, expected_bytes):
    """Strict single-ESM-module profile, not a general Workers bundle verifier."""
    result = object_value(result)
    require(result.get("id") == version_id(expected_id), "VERSION_ID_MISMATCH")
    require(isinstance(module_name, str) and module_name.endswith((".js", ".mjs"))
            and "/" not in module_name and "\\" not in module_name,
            "INVALID_EXPECTED_MODULE_NAME")
    require(result.get("main_module") == module_name
            and not result.get("main_script_base64"), "MAIN_MODULE_MISMATCH")
    modules = result.get("modules")
    require(isinstance(modules, list) and len(modules) == 1, "EXACT_MODULE_SET_REQUIRED")
    module = object_value(modules[0])
    require(module.get("name") == module_name
            and module.get("content_type") == "application/javascript+module",
            "MODULE_IDENTITY_MISMATCH")
    encoded = module.get("content_base64")
    require(isinstance(encoded, str) and len(encoded) <= 4 * ((MAX_MODULE_BYTES + 2) // 3),
            "INVALID_MODULE_BYTES")
    try:
        actual = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error):
        require(False, "INVALID_MODULE_BYTES")
    digest = module_digest(actual)
    require(digest == module_digest(expected_bytes) and actual == expected_bytes,
            "MODULE_CONTENT_MISMATCH")
    return digest


def read_active_module_evidence(read, expected_id, module_name, expected_bytes):
    """Read specific version's modules, refusing a concurrent deployment change."""
    expected_id = version_id(expected_id)
    require(active_version(read) == expected_id, "ACTIVE_VERSION_CHANGED")
    result = read("workers/" + WORKER + "/versions/" + expected_id + "?include=modules").get("result")
    digest = verify_single_module_version(result, expected_id, module_name, expected_bytes)
    require(active_version(read) == expected_id, "ACTIVE_VERSION_CHANGED")
    return digest


# Initial readback on 2026-12-12: workflow 48947145473/cloud 150545626155.
# The historical source is the exact first-deploy SHA, NOT the later verifier SHA.
INITIAL_SHA = "49eb9c734d5f9becada644e7dcf76316d774cc5c"
INITIAL_VERSION = "e8ebdcac-f879-4171-82ef-9eb3e4fb4c6e"


def verify_initial_source_context(trusted_main_sha, command=git, request=api):
    require(isinstance(trusted_main_sha, str) and SHA.fullmatch(trusted_main_sha) is not None,
            "EXACT_SOURCE_SHA_REQUIRED")
    require(command("rev-parse", "HEAD") == trusted_main_sha
            and request("branches/main").get("commit", {}).get("sha") == trusted_main_sha,
            "MAIN_MOVED")
    require(INITIAL_SHA in command("rev-list", "--first-parent", trusted_main_sha).splitlines(),
            "SOURCE_NOT_IN_MAIN_HISTORY")
    require(command("show", INITIAL_SHA + ":VERSION") == "0.1.90", "INVALID_VERSION")
    tag = request("git/ref/tags/v0.1.90").get("object", {})
    require(tag.get("type") == "commit" and tag.get("sha") == INITIAL_SHA,
            "EXACT_MICROVERSION_TAG_REQUIRED")
    for workflow in WORKFLOWS:
        exact_pass(INITIAL_SHA, workflow, request)
    require(request("branches/main").get("commit", {}).get("sha") == trusted_main_sha,
            "MAIN_MOVED")
    return True


def read_initial_evidence(read, bundle_dir, probe_state):
    from pathlib import Path
    root = Path(bundle_dir)
    require(root.is_dir() and not root.is_symlink(), "BUNDLE_DIRECTORY_REQUIRED")
    entries = [p for p in root.iterdir() if p.suffix in (".js", ".mjs")]
    require(len(entries) == 1 and entries[0].is_file() and not entries[0].is_symlink(),
            "EXACT_MODULE_SET_REQUIRED")
    entry = entries[0]
    with entry.open("rb") as stream:
        content = stream.read(MAX_MODULE_BYTES + 1)
    module_digest(content)
    require(probe_state(read) == INITIAL_VERSION, "ACTIVE_VERSION_CHANGED")
    digest = read_active_module_evidence(read, INITIAL_VERSION, entry.name, content)
    require(probe_state(read) == INITIAL_VERSION, "ACTIVE_VERSION_CHANGED")
    return digest


def initial_source_main():
    import argparse
    import os
    from maximus_deploy import Cloudflare, disabled_state, gate, preflight, Refuse
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected-sha", required=True)
    parser.add_argument("--bundle-dir", required=True)
    args = parser.parse_args()
    gate(args.expected_sha)
    verify_initial_source_context(args.expected_sha)
    cf = Cloudflare(os.environ.get("CLOUDFLARE_ACCOUNT_ID", ""),
                    os.environ.get("CLOUDFLARE_API_TOKEN", ""))
    exists, _ = preflight(cf.read)
    require(exists, "WORKER_MISSING")
    digest = read_initial_evidence(cf.read, args.bundle_dir, disabled_state)
    require(api("branches/main").get("commit", {}).get("sha") == args.expected_sha,
            "MAIN_MOVED")
    print("MAXIMUS_INITIAL_SOURCE_PASS", INITIAL_SHA, INITIAL_VERSION, digest, flush=True)


if __name__ == "__main__":
    from maximus_deploy import Refuse
    try:
        initial_source_main()
    except Refuse as exc:
        print("MAXIMUS_REFUSED", str(exc), flush=True)
        raise SystemExit(1) from None
    except Exception:
        print("MAXIMUS_INITIAL_SOURCE_UNEXPECTED_ERROR", flush=True)
        raise SystemExit(1) from None
