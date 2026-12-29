import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_registry import load_registry
from backend_process_protocol import ProtocolError, make_request, validate_event, validate_response


class BackendProcessProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        registry = load_registry(ROOT / "config" / "generation-backends.json")
        cls.backends = {item["id"]: item for item in registry["backends"]}

    def request(self):
        return make_request(self.backends["next"], request_id="suite-test-1", operation="identity")

    def test_request_binds_registered_identity(self):
        request = self.request()
        backend = self.backends["next"]
        self.assertEqual(backend["source_repository"], request["source_repository"])
        self.assertEqual(backend["source_commit"], request["source_revision"])

    def test_request_snapshots_parameters_and_rejects_mutation(self):
        params = {"nested": {"items": [1, 2]}}
        request = make_request(self.backends["next"], request_id="suite-test-2",
                               operation="diagnostics", parameters=params)
        params["nested"]["items"].append(3)
        self.assertEqual([1, 2], request["parameters"]["nested"]["items"])
        for operation in ("install", "execute", "remaster", "unknown"):
            with self.assertRaises(ProtocolError):
                make_request(self.backends["next"], request_id="suite-test-3", operation=operation)

    def test_request_rejects_non_json_values(self):
        with self.assertRaises(ProtocolError):
            make_request(self.backends["next"], request_id="suite-test-4",
                         operation="identity", parameters={"bad": float("nan")})

    def test_response_requires_matching_identity_and_exclusive_payload(self):
        request = self.request()
        response = {
            "protocol_version": "v1", "request_id": request["request_id"],
            "backend_id": request["backend_id"], "source_repository": request["source_repository"],
            "source_revision": request["source_revision"], "status": "ok",
            "result": {"version": "fixture"}, "error": None,
        }
        self.assertEqual("ok", validate_response(response, request)["status"])
        with self.assertRaises(ProtocolError):
            validate_response({**response, "source_revision": "0" * 40}, request)
        with self.assertRaises(ProtocolError):
            validate_response({**response, "error": {"code": "BAD", "message": "bad"}}, request)

    def test_event_rejects_identity_mismatch_and_bad_sequence(self):
        request = self.request()
        event = {
            "protocol_version": "v1", "request_id": request["request_id"],
            "backend_id": request["backend_id"], "source_repository": request["source_repository"],
            "source_revision": request["source_revision"], "sequence": 1,
            "event_type": "started", "payload": {},
        }
        self.assertEqual(1, validate_event(event, request)["sequence"])
        with self.assertRaises(ProtocolError):
            validate_event({**event, "sequence": True}, request)
        with self.assertRaises(ProtocolError):
            validate_event({**event, "backend_id": "legacy"}, request)


if __name__ == "__main__":
    unittest.main()
