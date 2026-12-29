import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_registry import load_registry
from backend_process_protocol import ProtocolError, make_request
from backend_process_event_stream import EventStreamValidator


class BackendProcessEventStreamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        registry = load_registry(ROOT / "config" / "generation-backends.json")
        cls.backend = next(item for item in registry["backends"] if item["id"] == "next")

    def setUp(self):
        self.request = make_request(self.backend, request_id="stream-test-1", operation="diagnostics")
        self.validator = EventStreamValidator(self.request)

    def event(self, sequence, event_type):
        return {
            "protocol_version": "v1", "request_id": self.request["request_id"],
            "backend_id": self.request["backend_id"],
            "source_repository": self.request["source_repository"],
            "source_revision": self.request["source_revision"],
            "sequence": sequence, "event_type": event_type, "payload": {},
        }

    def test_accepts_ordered_lifecycle(self):
        self.validator.accept(self.event(1, "started"))
        self.validator.accept(self.event(2, "progress"))
        self.validator.accept(self.event(3, "completed"))
        self.assertTrue(self.validator.terminal)
        self.assertEqual(3, self.validator.last_sequence)

    def test_rejects_gap_replay_and_post_terminal(self):
        with self.assertRaises(ProtocolError):
            self.validator.accept(self.event(2, "started"))
        self.validator.accept(self.event(1, "started"))
        with self.assertRaises(ProtocolError):
            self.validator.accept(self.event(3, "progress"))
        self.validator.accept(self.event(2, "failed"))
        with self.assertRaises(ProtocolError):
            self.validator.accept(self.event(3, "progress"))

    def test_rejects_repeated_started(self):
        self.validator.accept(self.event(1, "started"))
        with self.assertRaises(ProtocolError):
            self.validator.accept(self.event(2, "started"))

    def test_request_identity_is_snapshotted(self):
        original_event = self.event(1, "started")
        self.request["request_id"] = "retargeted-request"
        self.validator.accept(original_event)
        with self.assertRaises(ProtocolError):
            self.validator.accept(self.event(2, "progress"))

    def test_rejects_incomplete_request_identity(self):
        with self.assertRaises(ProtocolError):
            EventStreamValidator({"protocol_version": "v1", "request_id": "missing-fields"})


if __name__ == "__main__":
    unittest.main()
