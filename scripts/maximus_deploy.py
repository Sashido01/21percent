#!/usr/bin/env python3
"""MAXIMUS initial deployment; no Telegram credentials, no overwrite or rollback writes."""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from repository_maintenance import api, verified_workflow_run, REPO, SHA

ROOT = Path(__file__).resolve().parents[1]
WORKER = "maximus-21percent"
WORKFLOWS = ("quality.yml", "portal-public.yml", "maximus-runtime.yml")
ID = re.compile(r"[0-9a-f]{32}")
UUID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
SUBDOMAIN = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")

class Refuse(Exception):
    pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def require(condition, code):
    if not condition:
        raise Refuse(code)

def exact_pass(sha, workflow, request=api):
    def candidate(run):
        return (type(run.get("id")) is int and run["id"] > 0
                and verified_workflow_run(run, sha, workflow))
    scoped = request("actions/workflows/" + workflow + "/runs", branch="main",
                     event="push", head_sha=sha, status="success", per_page=100)
    for result in (scoped,):
        for run in result.get("workflow_runs", []):
            if candidate(run):
                detail = request("actions/runs/" + str(run["id"]))
                if detail.get("id") == run["id"] and candidate(detail):
                    return run["id"]
    for run in request("actions/runs", per_page=100).get("workflow_runs", []):
        if candidate(run):
            detail = request("actions/runs/" + str(run["id"]))
            if detail.get("id") == run["id"] and candidate(detail):
                return run["id"]
    raise Refuse("EXACT_CI_REQUIRED")

def check_context(expected, env, local_sha, version, request=api):
    require(bool(SHA.fullmatch(expected)), "INVALID_EXPECTED_SHA")
    require(env.get("GITHUB_REPOSITORY") == REPO and
            env.get("GITHUB_REF") == "refs/heads/main" and
            env.get("GITHUB_EVENT_NAME") == "workflow_dispatch" and
            env.get("GITHUB_SHA") == expected == local_sha, "TRUSTED_MAIN_REQUIRED")
    require(request("branches/main").get("commit", {}).get("sha") == expected,
            "MAIN_MOVED")
    require(bool(re.fullmatch(r"\d+\.\d+\.\d+", version)), "INVALID_VERSION")
    tag = request("git/ref/tags/v" + version).get("object", {})
    require(tag.get("type") == "commit" and tag.get("sha") == expected,
            "EXACT_MICROVERSION_TAG_REQUIRED")
    return [exact_pass(expected, wf, request) for wf in WORKFLOWS]

def gate(expected):
    local = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    runs = check_context(expected, os.environ, local, (ROOT / "VERSION").read_text().strip())
    print("MAXIMUS_GATE_PASS", expected, "runs", *runs, flush=True)

def validate_config(config):
    # Initial-only deployment contract. Reject extra settings, routes, bindings or migrations.
    expected = {"name": WORKER, "main": "bot/cloudflare-worker.mjs",
        "compatibility_date": "2026-12-01", "workers_dev": True, "preview_urls": False,
        "observability": {"enabled": False}, "vars": {"MAXIMUS_ENABLED": "0"},
        "durable_objects": {"bindings": [{"name": "DELIVERY", "class_name": "MaximusDelivery"}]},
        "migrations": [{"tag": "v1", "new_sqlite_classes": ["MaximusDelivery"]}]}
    require(config == expected, "UNREVIEWED_WORKER_CONFIG")

class Cloudflare:
    def __init__(self, account, token):
        require(bool(ID.fullmatch(account)) and bool(token) and
                not any(c.isspace() for c in token), "CLOUDFLARE_CREDENTIALS_REQUIRED")
        self.base = "https://api.cloudflare.com/client/v4/accounts/" + account + "/workers/"
        self.token = token
        self.opener = build_opener(NoRedirect())

    def read(self, path):
        # Paths are constructed internally; never forward authorization on redirects.
        request = Request(self.base + path, headers={"Authorization": "Bearer " + self.token,
                          "Accept": "application/json", "User-Agent": "21percent-maximus"})
        try:
            with self.opener.open(request, timeout=20) as response:
                raw = response.read(4_000_001)
            require(len(raw) <= 4_000_000, "CLOUDFLARE_RESPONSE_TOO_LARGE")
            data = json.loads(raw)
        except HTTPError as exc:
            code = exc.code
            exc.close()
            raise Refuse("CLOUDFLARE_HTTP_" + str(code)) from None
        except (URLError, TimeoutError, ValueError):
            raise Refuse("CLOUDFLARE_READ_FAILED") from None
        require(isinstance(data, dict) and data.get("success") is True
                and "result" in data, "CLOUDFLARE_INVALID_RESPONSE")
        return data

def inventory(read):
    count = None
    seen = set()
    for page in range(1, 101):
        data = read("workers?page=" + str(page) + "&per_page=100&order_by=name&order=asc")
        rows, info = data.get("result"), data.get("result_info")
        require(isinstance(rows, list) and isinstance(info, dict), "INCOMPLETE_INVENTORY")
        total = info.get("total_count")
        require(type(total) is int and 0 <= total <= 10000 and info.get("page") == page
                and len(rows) <= 100, "INCOMPLETE_INVENTORY")
        require(count is None or total == count, "INVENTORY_CHANGED")
        count = total
        for row in rows:
            require(isinstance(row, dict) and isinstance(row.get("name"), str)
                    and row["name"] and row["name"] not in seen, "INCOMPLETE_INVENTORY")
            seen.add(row["name"])
        require(len(seen) <= count, "INCOMPLETE_INVENTORY")
        if len(seen) == count:
            return WORKER in seen
        require(len(rows) == 100, "INCOMPLETE_INVENTORY")
    raise Refuse("INVENTORY_LIMIT")

def preflight(read):
    sub = read("subdomain").get("result", {}).get("subdomain")
    require(isinstance(sub, str) and bool(SUBDOMAIN.fullmatch(sub)), "WORKERS_DEV_SUBDOMAIN_REQUIRED")
    exists = inventory(read)
    return exists, "https://" + WORKER + "." + sub + ".workers.dev"

def active_version(read):
    result = read("scripts/" + WORKER + "/deployments?per_page=1").get("result")
    require(isinstance(result, dict), "DEPLOYMENT_READBACK_REQUIRED")
    deployments = result.get("deployments")
    require(isinstance(deployments, list) and bool(deployments), "DEPLOYMENT_READBACK_REQUIRED")
    versions = deployments[0].get("versions")
    require(isinstance(versions, list) and len(versions) == 1
            and versions[0].get("percentage") == 100, "UNEXPECTED_DEPLOYMENT_SPLIT")
    version = versions[0].get("version_id")
    require(isinstance(version, str) and bool(UUID.fullmatch(version)), "INVALID_VERSION_ID")
    return version

def verify_disabled(read, url):
    settings = read("scripts/" + WORKER + "/settings").get("result")
    require(isinstance(settings, dict), "SETTINGS_READBACK_REQUIRED")
    bindings = settings.get("bindings")
    require(isinstance(bindings, list), "SETTINGS_READBACK_REQUIRED")
    flags = [b for b in bindings if b.get("name") == "MAXIMUS_ENABLED"]
    require(len(flags) == 1 and flags[0].get("type") == "plain_text"
            and flags[0].get("text") == "0", "WORKER_NOT_DISABLED")
    require(not any(b.get("name") in {"MAXIMUS_BOT_TOKEN", "TELEGRAM_WEBHOOK_SECRET"} for b in bindings),
            "UNEXPECTED_TELEGRAM_BINDINGS")
    sub = read("scripts/" + WORKER + "/subdomain").get("result")
    require(isinstance(sub, dict) and sub.get("enabled") is True
            and sub.get("previews_enabled") is False, "ROUTE_READBACK_REQUIRED")
    version = active_version(read)
    # No credentials or real Telegram content are sent to the public endpoint.
    req = Request(url + "/telegram", data=b"{}", headers={"Content-Type": "application/json"}, method="POST")
    try:
        with build_opener(NoRedirect()).open(req, timeout=20):
            raise Refuse("EXPECTED_DISABLED_503")
    except HTTPError as exc:
        try:
            require(exc.code == 503 and exc.read(256) == b"Unavailable"
                    and "no-store" in exc.headers.get("Cache-Control", ""), "EXPECTED_DISABLED_503")
        finally:
            exc.close()
    except (URLError, TimeoutError):
        raise Refuse("DISABLED_PROBE_UNREACHABLE") from None
    return version

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=("gate", "preflight", "first-deploy"))
    parser.add_argument("--expected-sha", required=True)
    args = parser.parse_args()
    gate(args.expected_sha)
    if args.operation == "gate":
        return
    validate_config(json.loads((ROOT / "wrangler.jsonc").read_text()))
    cf = Cloudflare(os.environ.get("CLOUDFLARE_ACCOUNT_ID", ""),
                    os.environ.get("CLOUDFLARE_API_TOKEN", ""))
    exists, url = preflight(cf.read)
    print("MAXIMUS_PREFLIGHT_PASS", "EXISTS" if exists else "ABSENT", flush=True)
    if args.operation == "preflight":
        if exists:
            print("CURRENT_VERSION", active_version(cf.read), flush=True)
        return
    require(not exists, "EXISTING_WORKER_NOT_OVERWRITTEN")
    # Check main again immediately before the single write. No automatic retry.
    gate(args.expected_sha)
    result = subprocess.run([str(ROOT / "node_modules/.bin/wrangler"), "deploy",
                             "--config", "wrangler.jsonc"], cwd=ROOT, timeout=180,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    require(result.returncode == 0, "DEPLOY_WRITE_UNCERTAIN_READBACK_REQUIRED")
    version = verify_disabled(cf.read, url)
    print("MAXIMUS_DISABLED_DEPLOY_PASS", args.expected_sha, version, url, flush=True)

if __name__ == "__main__":
    try:
        main()
    except Refuse as exc:
        print("MAXIMUS_REFUSED", str(exc), flush=True)
        raise SystemExit(1) from None
    except Exception:
        # Never publish API response, token, account ID, or raw exception.
        print("MAXIMUS_STOP_UNEXPECTED_ERROR_READBACK_REQUIRED", flush=True)
        raise SystemExit(1) from None
