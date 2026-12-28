import sys
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_registry import load_registry
from backend_process_protocol import (
    ProtocolError,
    make_request,
    validate_event,
    validate_response,
)


class BackendProcessProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        registry = load_registry(ROOT / "config" / "generation-backends.json")
        cls.backends = {item["id"]: item for item in registry["backends"]}

    def request(self, backend_id="next", **kwargs):
        return make_request(
            self.backends[backend_id],
            request_id="suite-test-1",
            operation="identity",
            **kwargs,
        )

    def response(self, request, **changes):
        result = {
            "protocol_version": "v1",
            "request_id": request["request_id"],
            "backend_id": request["backend_id"],
            "source_repository": request["source_repository"],
            "source_revision": request["source_revision"],
            "status": "ok",
            "result": {"version": "test-fixture"},
            "error": None,
        }
        result.update(changes)
        return result

    def event(self, request, **changes):
        result = {
            "protocol_version": "v1",
            "request_id": request["request_id"],
            "backend_id": request["backend_id"],
            "source_repository": request["source_repository"],
            "source_revision": request["source_revision"],
            "sequence": 1,
            "event_type": "started",
            "payload": {},
        }
        result.update(changes)
        return result

    def test_request_binds_exact_registered_backend_identity(self):
        request = self.request("legacy", parameters={"detail": "brief"})
        backend = self.backends["legacy"]
        self.assertEqual("legacy", request["backend_id"])
        self.assertEqual(backend["source_repository"], request["source_repository"])
        self.assertEqual(backend["source_commit"], request["source_revision"])
        self.assertEqual("identity", request["operation"])

    def test_request_parameters_are_isolated(self):
        parameters = {"nested": {"items": [1, 2]}}
        request = self.request(parameters=parameters)
        parameters["nested"]["items"].append(3)
        self.assertEqual([1, 2], request["parameters"]["nested"]["items"])

    def test_request_rejects_mutating_or_unknown_operations(self):
        for operation in ("produce", "remaster", "install", "execute", "unknown"):
            with self.subTest(operation=operation):
                with self.assertRaises(ProtocolError):
                    make_request(
                        self.backends["next"],
                        request_id="suite-test-2",
                        operation=operation,
                    )

    def test_request_rejects_non_json_parameters(self):
        with self.assertRaises(ProtocolError):
            self.request(parameters={"bad": float("nan")})
        with self.assertRaises(ProtocolError):
            self.request(parameters={"bad": (1, 2)})

    def test_response_accepts_matching_success(self):
        request = self.request()
        result = validate_response(self.response(request), request)
        self.assertEqual("ok", result["status"])

    def test_response_rejects_backend_revision_mismatch(self):
        request = self.request()
        with self.assertRaises(ProtocolError):
            validate_response(
                self.response(request, source_revision="0" * 40), request
            )

    def test_response_requires_exclusive_success_or_error_payload(self):
        request = self.request()
        with self.assertRaises(ProtocolError):
            validate_response(
                self.response(request, error={"code": "BAD", "message": "bad"}),
                request,
            )
        with self.assertRaises(ProtocolError):
            validate_response(
                self.response(
                    request,
                    status="error",
                    result={"unexpected": True},
                    error={"code": "BACKEND_ERROR", "message": "Backend request failed"},
                ),
                request,
            )

    def test_response_rejects_unexpected_fields(self):
        request = self.request()
        with self.assertRaises(ProtocolError):
            validate_response(self.response(request, shell_command="rm -rf /"), request)

    def test_event_accepts_matching_identity_and_positive_sequence(self):
        request = self.request()
        result = validate_event(
            self.event(request, event_type="progress", sequence=2, payload={"percent": 50}),
            request,
        )
        self.assertEqual(2, result["sequence"])

    def test_event_rejects_boolean_sequence(self):
        request = self.request()
        with self.assertRaises(ProtocolError):
            validate_event(self.event(request, sequence=True), request)

    def test_event_rejects_mismatched_identity_and_unknown_event_type(self):
        request = self.request()
        with self.assertRaises(ProtocolError):
            validate_event(self.event(request, backend_id="legacy"), request)
        with self.assertRaises(ProtocolError):
            validate_event(self.event(request, event_type="execute"), request)

    def test_event_rejects_unexpected_fields(self):
        request = self.request()
        with self.assertRaises(ProtocolError):
            validate_event(self.event(request, command="sudo coa remaster"), request)


if __name__ == "__main__":
    unittest.main()
