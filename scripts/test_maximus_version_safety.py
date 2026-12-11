import copy
import unittest
from maximus_deploy import Refuse, WORKER
from maximus_version_safety import disabled_version_contract, screen_disabled_pair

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


if __name__ == "__main__":
    unittest.main()
