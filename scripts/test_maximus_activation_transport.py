import json
import unittest
from io import BytesIO, StringIO
from contextlib import redirect_stdout
from email.message import Message
from urllib.error import HTTPError
from maximus_deploy import Refuse, WORKER
from maximus_activate import APPROVED_URL, DEPLOYMENTS, VERSIONS
from maximus_activation_transport import ActivationCloudflare, probe_enabled, verify_enabled_state
from maximus_version_safety import INITIAL_VERSION
from test_maximus_stage import fixture, TARGET, DIGEST, SECRET
from test_maximus_activate import DEPLOYMENT


class Response(BytesIO):
    def __init__(self, code, body, cache="no-store", challenge=""):
        super().__init__(body)
        self.code = code
        self.headers = Message()
        self.headers["Cache-Control"] = cache
        self.headers["cf-mitigated"] = challenge


class ActivationTransport(unittest.TestCase):
    def test_exact_deployment_only(self):
        cf = ActivationCloudflare("a" * 32, "synthetic-token", TARGET)
        requests = []
        expected = {"strategy": "percentage", "versions": [{"version_id": TARGET, "percentage": 100}]}
        class Opener:
            def open(self, request, timeout):
                requests.append(request)
                return BytesIO(json.dumps({"success": True, "result": {"id": DEPLOYMENT,
                    **expected, "secret": SECRET}}).encode())
        cf.opener = Opener()
        result = cf.create_deployment(DEPLOYMENTS, expected)
        self.assertEqual(result["result"], {"id": DEPLOYMENT, **expected})
        self.assertEqual(requests[0].get_method(), "POST")
        self.assertEqual(json.loads(requests[0].data), expected)
        self.assertTrue(requests[0].full_url.endswith("/workers/" + DEPLOYMENTS))
        for path, payload in ((DEPLOYMENTS+"?force=true", expected),
                              (DEPLOYMENTS, expected | {"force": True}),
                              (DEPLOYMENTS, expected | {"versions": [{"version_id": INITIAL_VERSION, "percentage": 100}]})):
            with self.assertRaisesRegex(Refuse, "UNAPPROVED_DEPLOYMENT_WRITE"):
                cf.create_deployment(path, payload)
        self.assertEqual(len(requests), 1)

    def test_ambiguous_write_raises_once_without_leaking_body(self):
        cf = ActivationCloudflare("a" * 32, "synthetic-token", TARGET)
        calls = []
        class Opener:
            def open(self, request, timeout):
                calls.append(request)
                raise HTTPError(request.full_url, 500, SECRET, Message(), BytesIO(SECRET.encode()))
        cf.opener = Opener()
        with self.assertRaisesRegex(Refuse, "DEPLOY_WRITE_UNCERTAIN") as error:
            cf.create_deployment(DEPLOYMENTS, {"strategy": "percentage",
                "versions": [{"version_id": TARGET, "percentage": 100}]})
        self.assertEqual(len(calls), 1)
        self.assertNotIn(SECRET, str(error.exception))

    def test_ack_shape_diagnostics_and_no_second_attempt(self):
        for result in ({"id": DEPLOYMENT, "versions": [{"version_id": TARGET, "percentage": 100}], "secret": SECRET},
                       {"id": SECRET, "strategy": "percentage", "versions": []}):
            cf = ActivationCloudflare("a" * 32, "synthetic-token", TARGET)
            calls = []
            class Opener:
                def open(self, request, timeout):
                    calls.append(request)
                    return BytesIO(json.dumps({"success": True, "result": result}).encode())
            cf.opener = Opener()
            payload = {"strategy": "percentage", "versions": [{"version_id": TARGET, "percentage": 100}]}
            out = StringIO()
            with redirect_stdout(out), self.assertRaisesRegex(Refuse, "DEPLOY_WRITE_UNCERTAIN"):
                cf.create_deployment(DEPLOYMENTS, payload)
            self.assertIn("MAXIMUS_DEPLOY_ACK_PROFILE", out.getvalue())
            self.assertNotIn(SECRET, out.getvalue())
            self.assertNotIn(DEPLOYMENT, out.getvalue())
            with self.assertRaisesRegex(Refuse, "DEPLOYMENT_WRITE_ALREADY_ATTEMPTED"):
                cf.create_deployment(DEPLOYMENTS, payload)
            self.assertEqual(len(calls), 1)

    def test_probes_use_empty_json_exact_url_and_header_only_on_second(self):
        calls = []
        class Opener:
            def open(self, request, timeout):
                calls.append(request)
                status, body = (403, b"Forbidden") if len(calls)==1 else (400, b"Invalid request")
                raise HTTPError(request.full_url, status, "", Response(status, body).headers, BytesIO(body))
        evidence = probe_enabled(APPROVED_URL, SECRET, Opener())
        self.assertEqual(evidence, {"unauthorized": 403, "authenticated_invalid": 400, "exact_body_no_store": True})
        self.assertEqual(len(calls), 2)
        self.assertTrue(all(r.full_url == APPROVED_URL and r.data == b"{}" and r.get_method()=="POST" for r in calls))
        self.assertNotIn("x-telegram-bot-api-secret-token", {k.lower() for k,v in calls[0].header_items()})
        self.assertEqual({k.lower():v for k,v in calls[1].header_items()}["x-telegram-bot-api-secret-token"], SECRET)
        self.assertNotIn(SECRET, str(evidence))

    def test_wrong_probe_url_secret_or_response_refused(self):
        for url, secret in ((APPROVED_URL+"?a=1", SECRET), ("https://other.invalid/telegram", SECRET), (APPROVED_URL, "short")):
            with self.assertRaises(Refuse):
                probe_enabled(url, secret)
        for response in ((302, b"Forbidden", "no-store", ""),
                         (403, b"wrong", "no-store", ""),
                         (403, b"Forbidden", "public", ""),
                         (403, b"Forbidden", "no-store", "challenge")):
            class Opener:
                def open(self, request, timeout):
                    return Response(*response)
            self.assertFalse(probe_enabled(APPROVED_URL, SECRET, Opener())["exact_body_no_store"])

    def test_enabled_state_checks_namespace_and_active_version_before_after(self):
        for failure in ("", "namespace", "route", "active", "probe"):
            calls = []
            def read(path):
                calls.append(path)
                if path == "subdomain":
                    return {"result": {"subdomain": "malyshev-lex"}}
                if path.startswith("workers?page="):
                    return {"result": [{"name": WORKER}], "result_info": {"page": 1, "total_count": 1}}
                if path.endswith("/settings"):
                    result = fixture(True)
                    if failure == "namespace":
                        result["bindings"][0]["namespace_id"] = "b" * 32
                    return {"result": result}
                if path.endswith("/subdomain"):
                    return {"result": {"enabled": True, "previews_enabled": failure == "route"}}
                if path == DEPLOYMENTS + "?per_page=1":
                    active = INITIAL_VERSION if failure == "active" and calls.count(path)>1 else TARGET
                    return {"result": {"deployments": [{"versions": [{"version_id": active, "percentage": 100}]}]}}
                if path == VERSIONS + INITIAL_VERSION + "?include=modules":
                    return {"result": fixture()}
                if path == VERSIONS + TARGET + "?include=modules":
                    return {"result": fixture(True)}
                self.fail("unexpected path")
            def probe(url, secret):
                self.assertEqual((url, secret), (APPROVED_URL, SECRET))
                return {"unauthorized": 403, "authenticated_invalid": 400, "exact_body_no_store": failure!="probe"}
            if failure:
                with self.assertRaises(Refuse):
                    verify_enabled_state(read, TARGET, SECRET, digest=DIGEST, probe=probe)
            else:
                result = verify_enabled_state(read, TARGET, SECRET, digest=DIGEST, probe=probe)
                self.assertEqual(result["version"], TARGET)
                self.assertTrue(result["namespace_verified"] and result["bindings_verified"])
                self.assertNotIn(SECRET, str(result))


if __name__ == "__main__":
    unittest.main()
