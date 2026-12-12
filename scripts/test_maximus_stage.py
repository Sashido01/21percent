import base64
import hashlib
import unittest
from copy import deepcopy
from maximus_deploy import Refuse, WORKER
from maximus_version_safety import INITIAL_VERSION
from maximus_stage import staged_payload, verify_staged, stage_once

TARGET = "22345678-1234-1234-1234-123456789abc"
TOKEN = "123456:abcdefghijklmnopqrstuvwx"
SECRET = "synthetic_webhook_secret_" + "x" * 24
MODULE = b"export default {};"
DIGEST = hashlib.sha256(MODULE).hexdigest()
PATH = "workers/" + WORKER + "/versions"


def fixture(enabled=False):
    data = {"id": TARGET if enabled else INITIAL_VERSION,
            "main_module": "worker.js", "modules": [
                {"name": "worker.js", "content_type": "application/javascript+module",
                 "content_base64": base64.b64encode(MODULE).decode()}],
            "bindings": [
                {"name": "DELIVERY", "type": "durable_object_namespace",
                 "class_name": "MaximusDelivery", "namespace_id": "a" * 32},
                {"name": "MAXIMUS_ENABLED", "type": "plain_text", "text": "1" if enabled else "0"}],
            "compatibility_date": "2026-12-01T00:00:00Z",
            "limits": {"cpu_ms": 10}}
    if enabled:
        data["bindings"] += [{"name": name, "type": "secret_text"}
                             for name in ("MAXIMUS_BOT_TOKEN", "TELEGRAM_WEBHOOK_SECRET")]
    else:
        data["migration_tag"] = "v1"
    return data


class Stage(unittest.TestCase):
    def test_payload_exact_inherit_and_no_deploy(self):
        initial = fixture()
        payload = staged_payload(initial, TOKEN, SECRET, digest=DIGEST)
        self.assertIs(payload["deploy"], False)
        self.assertEqual(payload["bindings"][0], {"name": "DELIVERY", "type": "inherit",
                                                   "version_id": INITIAL_VERSION})
        self.assertNotIn("migrations", payload)
        self.assertNotIn("exports", payload)
        self.assertNotIn("env", payload)
        self.assertEqual(payload["bindings"][1]["text"], "1")
        self.assertEqual(payload["limits"], initial["limits"])
        self.assertTrue(verify_staged(initial, fixture(True), TARGET, digest=DIGEST))

    def test_invalid_credentials_or_baseline_refused(self):
        for token, secret in ((TOKEN+"\n", SECRET), (TOKEN, "short")):
            with self.assertRaisesRegex(Refuse, "INVALID_TELEGRAM_CREDENTIALS"):
                staged_payload(fixture(), token, secret, digest=DIGEST)
        for change in ({"id": TARGET}, {"migration_tag": "v2"},
                       {"compatibility_flags": ["nodejs_compat"]}, {"exports": {"X": {}}},
                       {"cache_options": {"enabled": True}}, {"placement": {"mode": "smart"}},
                       {"tail_consumers": [{"service": "other"}]}, {"logpush": True}):
            with self.assertRaises(Refuse):
                staged_payload(fixture() | change, TOKEN, SECRET, digest=DIGEST)

    def test_reject_namespace_module_secret_and_runtime_drift(self):
        initial = fixture()
        for change in ({"migrations": {"new_sqlite_classes": ["Other"]}},
                       {"limits": {"cpu_ms": 20}}, {"compatibility_flags": ["nodejs_compat"]}):
            with self.assertRaises(Refuse):
                verify_staged(initial, fixture(True) | change, TARGET, digest=DIGEST)
        for index, change in ((0, {"namespace_id": "b" * 32}),
                              (0, {"script_name": "other"}),
                              (1, {"text": "0"}), (2, {"type": "plain_text"}),
                              (3, {"text": SECRET})):
            target = fixture(True)
            target["bindings"][index].update(change)
            with self.assertRaises(Refuse):
                verify_staged(initial, target, TARGET, digest=DIGEST)
        target = fixture(True)
        target["modules"][0]["content_base64"] = base64.b64encode(b"other").decode()
        with self.assertRaisesRegex(Refuse, "MODULE_CONTENT_MISMATCH"):
            verify_staged(initial, target, TARGET, digest=DIGEST)

    def test_one_create_and_readback(self):
        calls = []
        def read(path):
            calls.append(path)
            return {"result": fixture(TARGET in path)}
        def create(path, payload):
            calls.append(("create", path, payload["deploy"]))
            return {"result": {"id": TARGET}}
        self.assertEqual(stage_once(read, create, lambda: INITIAL_VERSION, TOKEN, SECRET, digest=DIGEST), TARGET)
        self.assertEqual(calls, [PATH+"/"+INITIAL_VERSION+"?include=modules",
                                 ("create", PATH, False),
                                 PATH+"/"+TARGET+"?include=modules"])

    def test_uncertain_write_never_retried(self):
        calls = []
        def create(path, payload):
            calls.append(path)
            raise RuntimeError(SECRET)
        with self.assertRaisesRegex(Refuse, "STAGE_WRITE_UNCERTAIN_READBACK_REQUIRED") as error:
            stage_once(lambda _: {"result": fixture()}, create, lambda: INITIAL_VERSION,
                       TOKEN, SECRET, digest=DIGEST)
        self.assertEqual(calls, [PATH])
        self.assertNotIn(SECRET, str(error.exception))

    def test_active_change_prevents_create_or_pass(self):
        for sequence in ((TARGET,), (INITIAL_VERSION, TARGET),
                         (INITIAL_VERSION, INITIAL_VERSION, TARGET)):
            active = iter(sequence)
            calls = []
            def create(path, payload):
                calls.append(path)
                return {"result": {"id": TARGET}}
            with self.assertRaisesRegex(Refuse, "ACTIVE_VERSION_CHANGED"):
                stage_once(lambda path: {"result": fixture(TARGET in path)}, create,
                           lambda: next(active), TOKEN, SECRET, digest=DIGEST)
            self.assertEqual(len(calls), 1 if len(sequence)==3 else 0)


if __name__ == "__main__":
    unittest.main()
