import json
import unittest
from io import BytesIO
from email.message import Message
from urllib.error import HTTPError
from maximus_deploy import Refuse, WORKER
from maximus_stage_transport import (VERSIONS, inspect_initial, initial_only_inventory,
                                    diagnostic_profile, StagingCloudflare, telegram_absent,
                                    guarded_stage)
from maximus_version_safety import INITIAL_VERSION
from test_maximus_stage import fixture, TARGET, TOKEN, SECRET, DIGEST


class Response(BytesIO):
    pass


class Transport(unittest.TestCase):
    def reader(self, *, extra=False, mismatch=False, no_namespace=False):
        calls = []
        def read(path):
            calls.append(path)
            if path == "subdomain":
                return {"result": {"subdomain": "malyshev-lex"}}
            if path.startswith("workers?page="):
                return {"result": [{"name": WORKER}], "result_info": {"page": 1, "total_count": 1}}
            if path.endswith("/settings"):
                settings = fixture()
                if mismatch:
                    settings["bindings"][0]["namespace_id"] = "b" * 32
                return {"result": settings}
            if path.endswith("/subdomain"):
                return {"result": {"enabled": True, "previews_enabled": False}}
            if "/deployments?" in path:
                return {"result": {"deployments": [{"versions": [
                    {"version_id": INITIAL_VERSION, "percentage": 100}]}]}}
            if path == VERSIONS + "?page=1&per_page=20":
                rows = [{"id": INITIAL_VERSION}] + ([{"id": TARGET}] if extra else [])
                return {"result": rows, "result_info": {"page": 1, "total_count": len(rows)}}
            if path == VERSIONS + "/" + INITIAL_VERSION + "?include=modules":
                result = fixture()
                if no_namespace:
                    del result["bindings"][0]["namespace_id"]
                return {"result": result}
            self.fail("unexpected path")
        return read, calls

    def test_exact_initial_inspection_is_read_only(self):
        read, calls = self.reader()
        profile = []
        self.assertEqual(inspect_initial(read, digest=DIGEST, emit=profile.append),
                         "https://maximus-21percent.malyshev-lex.workers.dev")
        self.assertTrue(profile[0]["namespace_format_ok"])
        self.assertEqual(profile[0]["bindings_count"], 2)
        self.assertEqual(calls.count(VERSIONS + "?page=1&per_page=20"), 1)

    def test_extra_version_or_namespace_mismatch_refused(self):
        for options, reason in (({"extra": True}, "UNKNOWN_OR_EXISTING_STAGED_VERSION"),
                                ({"mismatch": True}, "ACTIVE_NAMESPACE_MISMATCH"),
                                ({"no_namespace": True}, "EXACT_DO_NAMESPACE_REQUIRED")):
            read, _ = self.reader(**options)
            with self.assertRaisesRegex(Refuse, reason):
                inspect_initial(read, digest=DIGEST)

    def test_inventory_incomplete_refused(self):
        for data in ({}, {"result": [{"id": INITIAL_VERSION}]},
                     {"result": [{"id": INITIAL_VERSION}],
                      "result_info": {"page": 1, "total_count": 2}}):
            with self.assertRaises(Refuse):
                initial_only_inventory(lambda _: data)

    def test_profile_does_not_expose_raw_metadata(self):
        data = fixture()
        data.update(author_email="private@example.invalid", secret=SECRET)
        result = diagnostic_profile(data)
        self.assertNotIn(SECRET, json.dumps(result))
        self.assertNotIn("private", json.dumps(result))
        self.assertNotIn("a" * 32, json.dumps(result))

    def test_transport_post_is_exact_and_no_raw_response(self):
        cf = StagingCloudflare("a" * 32, "synthetic-token")
        requests = []
        class Opener:
            def open(self, request, timeout):
                requests.append(request)
                return Response(json.dumps({"success": True,
                    "result": {"id": TARGET, "secret": SECRET}}).encode())
        cf.opener = Opener()
        result = cf.create_version(VERSIONS, {"deploy": False})
        self.assertEqual(result, {"result": {"id": TARGET}})
        self.assertEqual(requests[0].get_method(), "POST")
        self.assertTrue(requests[0].full_url.endswith("/workers/" + VERSIONS + "?deploy=false"))
        self.assertNotIn("deploy", json.loads(requests[0].data))
        for path, payload in ((VERSIONS + "?force=true", {"deploy": False}),
                              (VERSIONS, {"deploy": True}),
                              (VERSIONS, {"deploy": False, "migrations": {}})):
            with self.assertRaisesRegex(Refuse, "UNAPPROVED_STAGE_WRITE"):
                cf.create_version(path, payload)
        self.assertEqual(len(requests), 1)

    def test_telegram_read_allowlist_and_wrong_identity(self):
        for username, url in (("MaximusMD_bot", ""), ("OtherBot", ""),
                              ("MaximusMD_bot", "https://private.invalid/secret")):
            calls = []
            class Opener:
                def open(self, request, timeout):
                    method = request.full_url.rsplit("/", 1)[-1]
                    calls.append(method)
                    data = ({"is_bot": True, "username": username} if method == "getMe" else
                            {"url": url, "has_custom_certificate": False, "pending_update_count": 7})
                    return Response(json.dumps({"ok": True, "result": data}).encode())
            if username == "MaximusMD_bot" and not url:
                self.assertTrue(telegram_absent(TOKEN, Opener()))
                self.assertEqual(calls, ["getMe", "getWebhookInfo"])
            else:
                with self.assertRaises(Refuse) as exc:
                    telegram_absent(TOKEN, Opener())
                self.assertNotIn("private", str(exc.exception))
                self.assertEqual(calls, ["getMe"] if username == "OtherBot" else ["getMe", "getWebhookInfo"])

    def test_guarded_stage_only_one_write_and_repeat_refuses(self):
        read, _ = self.reader()
        calls = []
        staged = False
        def cloud_read(path):
            if path == VERSIONS + "?page=1&per_page=20" and staged:
                return {"result": [{"id": INITIAL_VERSION}, {"id": TARGET}],
                        "result_info": {"page": 1, "total_count": 2}}
            if path == VERSIONS + "/" + TARGET + "?include=modules":
                return {"result": fixture(True)}
            return read(path)
        def create(path, payload):
            nonlocal staged
            calls.append(("create", path, payload["deploy"]))
            staged = True
            return {"result": {"id": TARGET}}
        def recheck():
            calls.append("gate")
        def telegram():
            calls.append("telegram")
        args = (cloud_read, create, recheck, telegram, TOKEN, SECRET)
        self.assertEqual(guarded_stage(*args, digest=DIGEST,
                                      verify=lambda *_: INITIAL_VERSION), TARGET)
        self.assertEqual(calls, ["telegram", "gate", "telegram", "gate",
                                 ("create", VERSIONS, False)])
        with self.assertRaisesRegex(Refuse, "UNKNOWN_OR_EXISTING_STAGED_VERSION"):
            guarded_stage(*args, digest=DIGEST, verify=lambda *_: INITIAL_VERSION)
        self.assertEqual(len([v for v in calls if isinstance(v, tuple)]), 1)

    def test_guarded_stage_refuses_before_write_if_gate_or_telegram_fails(self):
        for fail in ("gate", "telegram", "probe"):
            read, _ = self.reader()
            def refusal():
                raise Refuse("TEST_REFUSAL")
            def create(*_):
                self.fail("unexpected write")
            def verify(*_):
                return TARGET if fail == "probe" else INITIAL_VERSION
            with self.assertRaises(Refuse):
                guarded_stage(read, create, refusal if fail == "gate" else lambda: None,
                              refusal if fail == "telegram" else lambda: None,
                              TOKEN, SECRET, digest=DIGEST, verify=verify)


if __name__ == "__main__":
    unittest.main()
