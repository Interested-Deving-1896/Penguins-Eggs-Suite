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
        self.request = make_request(
            self.backend, request_id="stream-test-1", operation="diagnostics"
        )
        self.validator = EventStreamValidator(self.request)

    def event(self, sequence, event_type, **extra):
        return {
            "protocol_version": "v1",
            "request_id": self.request["request_id"],
            "backend_id": self.request["backend_id"],
            "source_repository": self.request["source_repository"],
            "source_revision": self.request["source_revision"],
            "sequence": sequence,
            "event_type": event_type,
            "payload": {},
            **extra,
        }

    def test_accepts_started_progress_and_terminal(self):
        self.validator.accept(self.event(1, "started"))
        self.validator.accept(self.event(2, "progress"))
        accepted = self.validator.accept(self.event(3, "completed"))
        self.assertEqual("completed", accepted["event_type"])
        self.assertTrue(self.validator.terminal)
        self.assertEqual(3, self.validator.last_sequence)

    def test_accepts_failure_as_terminal(self):
        self.validator.accept(self.event(1, "started"))
        self.validator.accept(self.event(2, "failed"))
        self.assertTrue(self.validator.terminal)

    def test_requires_started_first(self):
        with self.assertRaises(ProtocolError):
            self.validator.accept(self.event(1, "progress"))

    def test_rejects_sequence_gaps_and_replays(self):
        self.validator.accept(self.event(1, "started"))
        with self.assertRaises(ProtocolError):
            self.validator.accept(self.event(3, "progress"))
        with self.assertRaises(ProtocolError):
            self.validator.accept(self.event(1, "progress"))

    def test_rejects_repeated_started(self):
        self.validator.accept(self.event(1, "started"))
        with self.assertRaises(ProtocolError):
            self.validator.accept(self.event(2, "started"))

    def test_rejects_events_after_terminal(self):
        self.validator.accept(self.event(1, "started"))
        self.validator.accept(self.event(2, "completed"))
        with self.assertRaises(ProtocolError):
            self.validator.accept(self.event(3, "progress"))

    def test_rejects_identity_mismatch_without_advancing_stream(self):
        bad = self.event(1, "started", source_revision="0" * 40)
        with self.assertRaises(ProtocolError):
            self.validator.accept(bad)
        self.assertEqual(0, self.validator.last_sequence)


if __name__ == "__main__":
    unittest.main()
