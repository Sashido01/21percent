import copy
import base64
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from maximus_deploy import Refuse, WORKER
from maximus_version_safety import (disabled_version_contract, screen_disabled_pair,
    source_snapshot, screen_source_pair, PROTECTED_SOURCE,
    verify_single_module_version, read_active_module_evidence, MAX_MODULE_BYTES,
    read_initial_evidence, INITIAL_VERSION)
from maximus_deploy import REPO

CURRENT = "12345678-1234-1234-1234-123456789abc"
TARGET = "22345678-1234-1234-1234-123456789abc"
OTHER = "32345678-1234-1234-1234-123456789abc"
NS = "a" * 32


def version(vid):
    return {"id": vid, "resources": {"bindings": [
        {"name": "MAXIMUS_ENABLED", "type": "plain_text", "text": "0"},
        {"name": "DELIVERY", "type": "durable_object_namespace",
         "class_name": "MaximusDelivery", "namespace_id": NS}],
        "script_runtime": {"compatibility_date": "2026-12-01",
                           "migration_tag": "v1", "usage_model": "standard"}}}


class VersionSafety(unittest.TestCase):
    def reader(self, target=None, active=(CURRENT, CURRENT)):
        target = version(TARGET) if target is None else target
        calls = []
        active_ids = iter(active)
        def read(path):
            calls.append(path)
            if path == "scripts/" + WORKER + "/deployments?per_page=1":
                return {"result": {"deployments": [{"versions": [
                    {"version_id": next(active_ids), "percentage": 100}]}]}}
            if path == "scripts/" + WORKER + "/versions/" + CURRENT:
                return {"result": version(CURRENT)}
            if path == "scripts/" + WORKER + "/versions/" + TARGET:
                return {"result": target}
            self.fail("unexpected path")
        return read, calls

    def test_exact_disabled_pair_get_only(self):
        read, calls = self.reader()
        self.assertTrue(screen_disabled_pair(read, CURRENT, TARGET))
        self.assertEqual(len(calls), 4)

    def test_namespace_drift_rejected(self):
        target = version(TARGET)
        target["resources"]["bindings"][1]["namespace_id"] = "b" * 32
        with self.assertRaisesRegex(Refuse, "CONTRACT_CHANGED"):
            screen_disabled_pair(self.reader(target)[0], CURRENT, TARGET)

    def test_missing_namespace_or_external_class_rejected(self):
        for change in ({"namespace_id": None}, {"script_name": "other"},
                       {"class_name": "OtherClass"}, {"environment": "staging"},
                       {"dispatch_namespace": "other"}):
            target = version(TARGET)
            target["resources"]["bindings"][1].update(change)
            with self.assertRaises(Refuse):
                disabled_version_contract(target, TARGET)

    def test_enabled_and_secret_bindings_rejected(self):
        target = version(TARGET)
        target["resources"]["bindings"][0]["text"] = "1"
        with self.assertRaises(Refuse):
            disabled_version_contract(target, TARGET)
        target = version(TARGET)
        target["resources"]["bindings"].append(
            {"name": "MAXIMUS_BOT_TOKEN", "type": "secret_text"})
        with self.assertRaises(Refuse):
            disabled_version_contract(target, TARGET)

    def test_migration_runtime_and_exports_drift_rejected(self):
        for change in ({"migration_tag": "v2"}, {"migration_tag": None},
                       {"compatibility_date": "2026-12-22"},
                       {"compatibility_flags": ["nodejs_compat"]},
                       {"exports": {"MaximusDelivery": {"type": "durable-object"}}}):
            target = version(TARGET)
            target["resources"]["script_runtime"].update(change)
            with self.assertRaises(Refuse):
                disabled_version_contract(target, TARGET)

    def test_active_change_before_and_after_read_rejected(self):
        for active in ((OTHER,), (CURRENT, OTHER)):
            with self.assertRaisesRegex(Refuse, "ACTIVE_VERSION_CHANGED"):
                screen_disabled_pair(self.reader(active=active)[0], CURRENT, TARGET)

    def test_id_mismatch_and_non_exact_inputs_rejected(self):
        with self.assertRaisesRegex(Refuse, "VERSION_ID_MISMATCH"):
            disabled_version_contract(version(OTHER), TARGET)
        for target in ("latest", "12345678", CURRENT):
            with self.assertRaises(Refuse):
                screen_disabled_pair(self.reader()[0], CURRENT, target)

    def test_duplicate_and_incomplete_metadata_rejected(self):
        target = version(TARGET)
        target["resources"]["bindings"][1]["name"] = "MAXIMUS_ENABLED"
        for value in (target, {"id": TARGET}, None):
            with self.assertRaises(Refuse):
                disabled_version_contract(value, TARGET)

    def test_runtime_limits_change_rejected(self):
        target = version(TARGET)
        target["resources"]["script_runtime"]["limits"] = {"cpu_ms": 100}
        with self.assertRaisesRegex(Refuse, "CONTRACT_CHANGED"):
            screen_disabled_pair(self.reader(target)[0], CURRENT, TARGET)


GIT_CURRENT = "a" * 40
GIT_TARGET = "b" * 40
GIT_MAIN = "c" * 40
BLOB = "d" * 40


class SourceSafety(unittest.TestCase):
    def fixtures(self, *, changed=None, missing=None, mode="100644",
                 history=True, tag_ok=True, ci_ok=True, main_moves=False):
        main_reads = 0

        def command(*args):
            if args == ("rev-parse", "HEAD"):
                return GIT_MAIN
            if args == ("rev-list", "--first-parent", GIT_MAIN):
                return "\n".join([GIT_MAIN, GIT_TARGET] + ([GIT_CURRENT] if history else []))
            if args[0] == "show":
                return "0.1.90" if args[1].startswith(GIT_CURRENT) else "0.1.91"
            if args[0] == "ls-tree":
                sha, path = args[1], args[3]
                if path == missing:
                    return ""
                blob = "e" * 40 if sha == GIT_TARGET and path == changed else BLOB
                return mode + " blob " + blob + "\t" + path
            self.fail("unexpected git command")

        def workflow_run(sha, workflow, run_id):
            return {"id": run_id, "head_sha": sha, "head_branch": "main",
                    "event": "push", "status": "completed",
                    "conclusion": "success" if ci_ok else "failure",
                    "path": ".github/workflows/" + workflow,
                    "repository": {"full_name": REPO},
                    "head_repository": {"full_name": REPO}}

        runs = {}
        def request(path, **params):
            nonlocal main_reads
            if path == "branches/main":
                main_reads += 1
                return {"commit": {"sha": GIT_TARGET if main_moves and main_reads > 1 else GIT_MAIN}}
            if path.startswith("git/ref/tags/"):
                sha = GIT_CURRENT if path.endswith("0.1.90") else GIT_TARGET
                return {"object": {"type": "commit", "sha": sha if tag_ok else GIT_MAIN}}
            if path.startswith("actions/workflows/"):
                sha = params["head_sha"]
                workflow = path.split("/")[2]
                run_id = len(runs) + 1
                runs[run_id] = workflow_run(sha, workflow, run_id)
                return {"workflow_runs": [runs[run_id]]}
            if path == "actions/runs":
                return {"workflow_runs": list(runs.values())}
            if path.startswith("actions/runs/"):
                return runs[int(path.rsplit("/", 1)[1])]
            self.fail("unexpected GitHub API path")
        return command, request

    def test_exact_verified_source_pair(self):
        command, request = self.fixtures()
        self.assertTrue(screen_source_pair(GIT_CURRENT, GIT_TARGET, GIT_MAIN,
                                           command, request))
        self.assertEqual(len(source_snapshot(GIT_CURRENT, command)), len(PROTECTED_SOURCE))

    def test_all_protected_blob_changes_rejected(self):
        for path in PROTECTED_SOURCE:
            command, request = self.fixtures(changed=path)
            with self.assertRaisesRegex(Refuse, "PROTECTED_SOURCE_CHANGED"):
                screen_source_pair(GIT_CURRENT, GIT_TARGET, GIT_MAIN, command, request)

    def test_missing_or_symlink_source_rejected(self):
        for options in ({"missing": "bot/delivery-ledger.mjs"}, {"mode": "120000"}):
            command, _ = self.fixtures(**options)
            with self.assertRaisesRegex(Refuse, "PROTECTED_SOURCE_MISSING_OR_NOT_REGULAR"):
                source_snapshot(GIT_CURRENT, command)

    def test_unverified_history_tag_ci_or_main_rejected(self):
        for options, reason in (({"history": False}, "SOURCE_NOT_IN_MAIN_HISTORY"),
                                ({"tag_ok": False}, "EXACT_MICROVERSION_TAG_REQUIRED"),
                                ({"ci_ok": False}, "EXACT_CI_REQUIRED"),
                                ({"main_moves": True}, "MAIN_MOVED")):
            command, request = self.fixtures(**options)
            with self.assertRaisesRegex(Refuse, reason):
                screen_source_pair(GIT_CURRENT, GIT_TARGET, GIT_MAIN, command, request)

    def test_same_or_symbolic_source_rejected(self):
        command, request = self.fixtures()
        for target in (GIT_CURRENT, "latest", "main"):
            with self.assertRaises(Refuse):
                screen_source_pair(GIT_CURRENT, target, GIT_MAIN, command, request)


class ModuleEvidence(unittest.TestCase):
    NAME = "cloudflare-worker.js"
    CONTENT = b"export default { fetch() { return new Response('synthetic'); } };"

    def fixture(self):
        return {"id": CURRENT, "main_module": self.NAME, "modules": [
            {"name": self.NAME, "content_type": "application/javascript+module",
             "content_base64": base64.b64encode(self.CONTENT).decode("ascii")}]}

    def test_exact_module_content(self):
        self.assertEqual(verify_single_module_version(self.fixture(), CURRENT, self.NAME, self.CONTENT),
                         hashlib.sha256(self.CONTENT).hexdigest())

    def test_content_drift_rejected(self):
        with self.assertRaisesRegex(Refuse, "MODULE_CONTENT_MISMATCH"):
            verify_single_module_version(self.fixture(), CURRENT, self.NAME, self.CONTENT + b" ")

    def test_extra_or_missing_modules_rejected(self):
        for modules in (None, [], self.fixture()["modules"] * 2):
            value = self.fixture() | {"modules": modules}
            with self.assertRaisesRegex(Refuse, "EXACT_MODULE_SET_REQUIRED"):
                verify_single_module_version(value, CURRENT, self.NAME, self.CONTENT)

    def test_wrong_version_name_type_or_main_rejected(self):
        for change in ({"id": TARGET}, {"main_module": "other.js"}, {"main_script_base64": "YQ=="}):
            with self.assertRaises(Refuse):
                verify_single_module_version(self.fixture() | change, CURRENT, self.NAME, self.CONTENT)
        for change in ({"name": "other.js"}, {"content_type": "text/plain"}):
            value = self.fixture()
            value["modules"][0].update(change)
            with self.assertRaises(Refuse):
                verify_single_module_version(value, CURRENT, self.NAME, self.CONTENT)

    def test_invalid_or_oversized_base64_rejected(self):
        for encoded in ("!", "", "A" * (4 * ((MAX_MODULE_BYTES + 2) // 3) + 1)):
            value = self.fixture()
            value["modules"][0]["content_base64"] = encoded
            with self.assertRaisesRegex(Refuse, "INVALID_MODULE_BYTES"):
                verify_single_module_version(value, CURRENT, self.NAME, self.CONTENT)

    def test_exact_active_readback_and_concurrent_change(self):
        for final in (CURRENT, TARGET):
            calls = []
            active = iter((CURRENT, final))
            def read(path):
                calls.append(path)
                if "/deployments?" in path:
                    return {"result": {"deployments": [{"versions": [
                        {"version_id": next(active), "percentage": 100}]}]}}
                self.assertEqual(path, "workers/" + WORKER + "/versions/" + CURRENT + "?include=modules")
                return {"result": self.fixture()}
            if final == CURRENT:
                self.assertEqual(read_active_module_evidence(read, CURRENT, self.NAME, self.CONTENT),
                                 hashlib.sha256(self.CONTENT).hexdigest())
            else:
                with self.assertRaisesRegex(Refuse, "ACTIVE_VERSION_CHANGED"):
                    read_active_module_evidence(read, CURRENT, self.NAME, self.CONTENT)
            self.assertEqual(len(calls), 3)


class InitialEvidence(unittest.TestCase):
    CONTENT = b"export default {};"
    NAME = "cloudflare-worker.js"

    def test_initial_bundle_and_metadata(self):
        def read(path):
            if "/deployments?" in path:
                return {"result": {"deployments": [{"versions": [
                    {"version_id": INITIAL_VERSION, "percentage": 100}]}]}}
            self.assertEqual(path, "workers/" + WORKER + "/versions/" + INITIAL_VERSION + "?include=modules")
            return {"result": {"id": INITIAL_VERSION, "main_module": self.NAME, "modules": [
                {"name": self.NAME, "content_type": "application/javascript+module",
                 "content_base64": base64.b64encode(self.CONTENT).decode("ascii")}]}}
        with TemporaryDirectory() as directory:
            path = Path(directory)
            (path / self.NAME).write_bytes(self.CONTENT)
            (path / (self.NAME + ".map")).write_text("{}")
            self.assertEqual(read_initial_evidence(read, path, lambda _: INITIAL_VERSION),
                             hashlib.sha256(self.CONTENT).hexdigest())
            with self.assertRaisesRegex(Refuse, "ACTIVE_VERSION_CHANGED"):
                read_initial_evidence(read, path, lambda _: TARGET)
            (path / "extra.js").write_bytes(self.CONTENT)
            with self.assertRaisesRegex(Refuse, "EXACT_MODULE_SET_REQUIRED"):
                read_initial_evidence(read, path, lambda _: INITIAL_VERSION)

    def test_initial_symlink_refused(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "content.txt").write_bytes(self.CONTENT)
            (path / self.NAME).symlink_to(path / "content.txt")
            with self.assertRaisesRegex(Refuse, "EXACT_MODULE_SET_REQUIRED"):
                read_initial_evidence(lambda _: self.fail("unexpected read"), path,
                                      lambda _: INITIAL_VERSION)


if __name__ == "__main__":
    unittest.main()
