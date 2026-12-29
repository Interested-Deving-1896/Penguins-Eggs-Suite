import hashlib
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT / "scripts"))

from backend_registry import load_registry
from backend_process_supervisor import (
    BackendProcessPolicy, SupervisorError, SupervisorLimits, run_read_only_probe,
)


class BackendProcessSupervisorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        registry = load_registry(ROOT / "config" / "generation-backends.json")
        cls.backends = {item["id"]: item for item in registry["backends"]}

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.cwd = self.root / "work"
        self.cwd.mkdir()
        self.executable = self.root / "fixture"
        self.executable.write_text(
            f"#!{sys.executable}\n"
            "import json, sys\n"
            "request = json.loads(sys.stdin.readline())\n"
            "response = {"
            "'protocol_version':'v1', 'request_id':request['request_id'], "
            "'backend_id':request['backend_id'], "
            "'source_repository':request['source_repository'], "
            "'source_revision':request['source_revision'], "
            "'status':'ok', 'result':{'fixture':True}, 'error':None}\n"
            "sys.stdout.write(json.dumps(response) + '\\n')\n"
        )
        self.executable.chmod(0o700)

    def tearDown(self):
        self.temp.cleanup()

    def policy(self, backend=None, **kwargs):
        backend = backend or self.backends["next"]
        values = {
            "backend_id": backend["id"],
            "source_repository": backend["source_repository"],
            "source_revision": backend["source_commit"],
            "executable": str(self.executable),
            "executable_sha256": hashlib.sha256(self.executable.read_bytes()).hexdigest(),
            "working_directory": str(self.cwd),
        }
        values.update(kwargs)
        return BackendProcessPolicy(**values)

    def test_runs_only_a_pinned_read_only_fixture(self):
        backend = self.backends["next"]
        result = run_read_only_probe(
            backend, self.policy(backend), allowed_policies={backend["id"]: self.policy(backend)}, request_id="fixture-1"
        )
        self.assertEqual("ok", result["status"])
        self.assertTrue(result["result"]["fixture"])

    def test_rejects_executable_artifact_hash_mismatch(self):
        backend = self.backends["next"]
        bad = self.policy(backend, executable_sha256="0" * 64)
        with self.assertRaises(SupervisorError):
            run_read_only_probe(backend, bad, allowed_policies={backend["id"]: bad}, request_id="fixture-hash")

    def test_rejects_malformed_executable_artifact_hash(self):
        backend = self.backends["next"]
        bad = self.policy(backend, executable_sha256="not-a-sha256")
        with self.assertRaises(SupervisorError):
            run_read_only_probe(backend, bad, allowed_policies={backend["id"]: bad}, request_id="fixture-hash-format")

    def test_rejects_identity_drift_before_launch(self):
        backend = self.backends["next"]
        bad = self.policy(backend, source_revision="0" * 40)
        with self.assertRaises(SupervisorError):
            run_read_only_probe(backend, bad, allowed_policies={backend["id"]: bad}, request_id="fixture-2")

    def test_rejects_policy_not_in_exact_allowlist(self):
        backend = self.backends["next"]
        approved = self.policy(backend)
        altered = self.policy(backend, argv=("--unapproved",))
        with self.assertRaises(SupervisorError):
            run_read_only_probe(
                backend, altered, allowed_policies={backend["id"]: approved},
                request_id="fixture-allowlist",
            )

    def test_rejects_unapproved_environment(self):
        backend = self.backends["next"]
        bad = self.policy(backend, environment=(("PATH", "/bin"),))
        with self.assertRaises(SupervisorError):
            run_read_only_probe(backend, bad, allowed_policies={backend["id"]: bad}, request_id="fixture-3")

    def test_bounds_stdout_and_kills_fixture(self):
        self.executable.write_text(f"#!{sys.executable}\nprint('x' * 200000)\n")
        self.executable.chmod(0o700)
        backend = self.backends["next"]
        with self.assertRaises(SupervisorError):
            run_read_only_probe(
                backend, self.policy(backend), allowed_policies={backend["id"]: self.policy(backend)}, request_id="fixture-4",
                limits=SupervisorLimits(timeout_seconds=3, stdout_bytes=128, stderr_bytes=128),
            )

    def test_bounds_and_discards_stderr(self):
        self.executable.write_text(f"#!{sys.executable}\nimport sys; sys.stderr.write('x' * 200000)\n")
        self.executable.chmod(0o700)
        backend = self.backends["next"]
        with self.assertRaises(SupervisorError):
            run_read_only_probe(
                backend, self.policy(backend), allowed_policies={backend["id"]: self.policy(backend)},
                request_id="fixture-stderr",
                limits=SupervisorLimits(timeout_seconds=3, stdout_bytes=128, stderr_bytes=128),
            )

    def test_successful_leader_exit_kills_background_descendants(self):
        marker = self.root / "descendant-survived"
        self.executable.write_text(
            f"#!{sys.executable}\n"
            "import json, os, sys, time\n"
            "request = json.loads(sys.stdin.readline())\n"
            "pid = os.fork()\n"
            "if pid == 0:\n"
            "    for fd in (0, 1, 2):\n"
            "        os.close(fd)\n"
            "    time.sleep(0.4)\n"
            f"    open({str(marker)!r}, 'w').write('survived')\n"
            "    os._exit(0)\n"
            "response = {"
            "'protocol_version':'v1', 'request_id':request['request_id'], "
            "'backend_id':request['backend_id'], "
            "'source_repository':request['source_repository'], "
            "'source_revision':request['source_revision'], "
            "'status':'ok', 'result':{'fixture':True}, 'error':None}\n"
            "sys.stdout.write(json.dumps(response) + '\\n')\n"
        )
        self.executable.chmod(0o700)
        backend = self.backends["next"]
        policy = self.policy(backend)
        result = run_read_only_probe(
            backend, policy, allowed_policies={backend["id"]: policy},
            request_id="fixture-descendant", limits=SupervisorLimits(timeout_seconds=2),
        )
        self.assertEqual("ok", result["status"])
        time.sleep(0.6)
        self.assertFalse(marker.exists(), "a background descendant survived successful probe completion")

    def test_timeout_kills_fixture(self):
        self.executable.write_text(f"#!{sys.executable}\nimport time; time.sleep(10)\n")
        self.executable.chmod(0o700)
        backend = self.backends["next"]
        with self.assertRaises(SupervisorError):
            run_read_only_probe(
                backend, self.policy(backend), allowed_policies={backend["id"]: self.policy(backend)}, request_id="fixture-5",
                limits=SupervisorLimits(timeout_seconds=0.2),
            )


if __name__ == "__main__":
    unittest.main()
