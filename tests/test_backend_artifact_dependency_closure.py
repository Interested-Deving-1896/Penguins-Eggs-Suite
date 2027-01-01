import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_artifact_dependency_closure import (
    DependencyClosureError,
    validate_dependency_closure,
)
from test_backend_artifact_manifest import valid_manifest


class ArtifactDependencyClosureTests(unittest.TestCase):
    def test_accepts_complete_transitive_closure(self):
        manifest = valid_manifest()
        manifest["artifacts"].append({
            "id": "plugin", "path": "/opt/backend/plugin.so", "type": "plugin",
            "mode": 0o444, "owner": "root:root", "size": 7, "sha256": "f" * 64,
        })
        manifest["dependency_edges"].append({"from": "runtime", "to": "plugin"})
        self.assertEqual(
            ["runner", "runtime", "plugin"],
            validate_dependency_closure(manifest, ["runner"]),
        )

    def test_rejects_unreachable_artifact(self):
        manifest = valid_manifest()
        manifest["dependency_edges"] = []
        with self.assertRaises(DependencyClosureError):
            validate_dependency_closure(manifest, ["runner"])

    def test_rejects_unknown_root(self):
        with self.assertRaises(DependencyClosureError):
            validate_dependency_closure(valid_manifest(), ["missing"])

    def test_rejects_empty_or_non_list_roots(self):
        for roots in ([], (), None, "runner"):
            with self.subTest(roots=roots), self.assertRaises(DependencyClosureError):
                validate_dependency_closure(valid_manifest(), roots)

    def test_rejects_duplicate_or_invalid_roots(self):
        for roots in (["runner", "runner"], [None], [""], [7]):
            with self.subTest(roots=roots), self.assertRaises(DependencyClosureError):
                validate_dependency_closure(valid_manifest(), roots)

    def test_multiple_roots_cover_disjoint_components(self):
        manifest = valid_manifest()
        self.assertEqual(
            ["runner", "runtime"],
            validate_dependency_closure(manifest, ["runner", "runtime"]),
        )

    def test_handles_long_dependency_chain_iteratively(self):
        manifest = valid_manifest()
        count = 1500
        manifest["artifacts"] = [
            {"id": f"node-{i}", "path": f"/opt/nodes/{i}", "type": "data",
             "mode": 0o444, "owner": "root:root", "size": 1, "sha256": "a" * 64}
            for i in range(count)
        ]
        manifest["dependency_edges"] = [
            {"from": f"node-{i}", "to": f"node-{i + 1}"}
            for i in range(count - 1)
        ]
        result = validate_dependency_closure(manifest, ["node-0"])
        self.assertEqual(count, len(result))
        self.assertEqual("node-0", result[0])
        self.assertEqual(f"node-{count - 1}", result[-1])


if __name__ == "__main__":
    unittest.main()
