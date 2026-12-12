import unittest
from unittest.mock import patch
from maximus_deploy import Refuse
from maximus_activate import APPROVED_URL, DEPLOYMENTS
from maximus_activation_entry import exact_inventory, guarded_activate, VERSION_LIST
from maximus_version_safety import INITIAL_VERSION
from test_maximus_stage import TARGET, DIGEST, SECRET


class Entry(unittest.TestCase):
    def test_inventory_exact_pair(self):
        for ids, total in (([INITIAL_VERSION, TARGET], 2), ([TARGET, TARGET], 2),
                           ([INITIAL_VERSION, TARGET, "other"], 3), ([INITIAL_VERSION, TARGET], 3)):
            def read(path):
                self.assertEqual(path, VERSION_LIST + "?page=1&per_page=20")
                return {"result": [{"id": i} for i in ids],
                        "result_info": {"page": 1, "total_count": total}}
            if ids == [INITIAL_VERSION, TARGET] and total == 2:
                exact_inventory(read, TARGET)
            else:
                with self.assertRaisesRegex(Refuse, "UNEXPECTED_VERSION_INVENTORY"):
                    exact_inventory(read, TARGET)

    def test_guarded_boundary_and_independent_probe(self):
        calls = []
        def check(read, target, **kw):
            calls.append("staged")
        def telegram():
            calls.append("telegram")
            return {"identity": True, "url": "", "has_custom_certificate": False, "pending_update_count": 0}
        def recheck():
            calls.append("main")
        def create(path, payload):
            calls.append(("write", path))
            return {"ack": True}
        def verify(read, target, secret, **kw):
            self.assertEqual((target, secret), (TARGET, SECRET))
            calls.append("enabled")
            return {"unauthorized_status": 403, "authenticated_invalid_status": 400}
        def activate(read, write, tg, probe, target, **kw):
            self.assertEqual(write(DEPLOYMENTS, {}), {"ack": True})
            self.assertEqual(probe(APPROVED_URL), {"unauthorized": 403,
                "authenticated_invalid": 400, "exact_body_no_store": True})
            return {"status": "ACTIVE"}
        with patch("maximus_activation_entry.exact_inventory", side_effect=lambda *a: calls.append("inventory")), \
             patch("maximus_activation_entry.disabled_state", return_value=INITIAL_VERSION), \
             patch("maximus_activation_entry.activate_once", side_effect=activate):
            result = guarded_activate(None, create, telegram, recheck, TARGET, SECRET,
                                      digest=DIGEST, check=check, verify=verify)
        self.assertEqual(result["status"], "ACTIVE")
        self.assertEqual(calls, ["staged", "telegram", "main", "inventory", "telegram",
                                 "main", ("write", DEPLOYMENTS), "enabled"])

    def test_wrong_secret_or_preflight_refuses_before_write(self):
        for secret, failure in (("short", "secret"), (SECRET, "preflight"), (SECRET, "telegram"),
                                (SECRET, "main")):
            def check(*a, **kw):
                if failure == "preflight":
                    raise Refuse("TEST")
            def telegram():
                return {"identity": True, "url": "foreign" if failure == "telegram" else "",
                        "has_custom_certificate": False, "pending_update_count": 0}
            def recheck():
                if failure == "main":
                    raise Refuse("TEST")
            with patch("maximus_activation_entry.activate_once", side_effect=AssertionError("unexpected activation")):
                with self.assertRaises(Refuse):
                    guarded_activate(None, None, telegram, recheck, TARGET, secret,
                                     digest=DIGEST, check=check)

    def test_final_drift_prevents_actual_write(self):
        def activate(read, write, tg, probe, target, **kw):
            with self.assertRaisesRegex(Refuse, "ACTIVE_VERSION_CHANGED"):
                write(DEPLOYMENTS, {})
            return {"status": "REVIEW"}
        with patch("maximus_activation_entry.exact_inventory"), \
             patch("maximus_activation_entry.disabled_state", return_value=TARGET), \
             patch("maximus_activation_entry.activate_once", side_effect=activate):
            result = guarded_activate(None, lambda *a: self.fail("unexpected write"),
                 lambda: {"identity": True, "url": "", "has_custom_certificate": False, "pending_update_count": 0},
                 lambda: None, TARGET, SECRET, digest=DIGEST, check=lambda *a, **kw: None)
        self.assertEqual(result["status"], "REVIEW")


if __name__ == "__main__":
    unittest.main()
