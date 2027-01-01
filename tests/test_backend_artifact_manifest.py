import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from backend_artifact_manifest import (
    ManifestError, _MAX_ARTIFACTS, _MAX_DEPENDENCY_EDGES,
    load_manifest, validate_manifest,
)


def valid_manifest():
    return {
        "schema_version": "1.0",
        "manifest_id": "fixture-linux-amd64-v1",
        "backend": {
            "id": "next",
            "source_repository": "Interested-Deving-1896/oa-tools",
            "source_commit": "a" * 40,
        },
        "target": {
            "os": "linux",
            "architecture": "x86_64",
            "abi": "gnu",
            "runtime_image_sha256": "b" * 64,
        },
        "operations": ["identity", "diagnostics"],
        "artifacts": [
            {"id": "runner", "path": "/opt/backend/runner", "type": "executable",
             "mode": 0o555, "owner": "root:root", "size": 1234, "sha256": "c" * 64},
            {"id": "runtime", "path": "/opt/runtime/lib/libc.so", "type": "library",
             "mode": 0o444, "owner": "root:root", "size": 5678, "sha256": "d" * 64},
        ],
        "dependency_edges": [{"from": "runner", "to": "runtime"}],
        "provenance": {
            "build_recipe_sha256": "e" * 64,
            "toolchain": "fixture-toolchain-1",
            "evidence_reference": "fixture://build/123",
        },
        "signature": {
            "signer": "fixture-signer",
            "algorithm": "fixture-algorithm",
            "value": "fixture-signature-bytes",
            "trust_root_reference": "fixture://trust/root",
        },
    }


class ArtifactManifestTests(unittest.TestCase):
    def test_json_schema_matches_validator_resource_and_id_limits(self):
        schema = json.loads((ROOT / "schemas/backend-artifact-manifest.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(_MAX_ARTIFACTS, schema["properties"]["artifacts"]["maxItems"])
        self.assertEqual(_MAX_DEPENDENCY_EDGES, schema["properties"]["dependency_edges"]["maxItems"])
        artifact_id = schema["properties"]["artifacts"]["items"]["properties"]["id"]
        self.assertEqual("^[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}$", artifact_id["pattern"])
        artifact_path = schema["properties"]["artifacts"]["items"]["properties"]["path"]
        self.assertEqual(
            r"^/(?!$)(?![\s\S]*(?:^|/)\.{1,2}(?:/|$))(?![\s\S]*//)(?![\s\S]*\\)(?![\s\S]*[*?])(?![\s\S]*/$)[\s\S]+$",
            artifact_path["pattern"],
        )

    def test_accepts_structurally_valid_manifest(self):
        self.assertEqual("fixture-linux-amd64-v1",
                         validate_manifest(valid_manifest())["manifest_id"])

    def test_schema_nonempty_strings_match_validator_whitespace_rule(self):
        schema = json.loads((ROOT / "schemas/backend-artifact-manifest.schema.json").read_text(encoding="utf-8"))
        locations = [
            schema["properties"]["manifest_id"],
            schema["properties"]["backend"]["properties"]["id"],
            schema["properties"]["backend"]["properties"]["source_repository"],
            schema["properties"]["target"]["properties"]["os"],
            schema["properties"]["target"]["properties"]["architecture"],
            schema["properties"]["target"]["properties"]["abi"],
            schema["properties"]["artifacts"]["items"]["properties"]["owner"],
            schema["properties"]["provenance"]["properties"]["toolchain"],
            schema["properties"]["provenance"]["properties"]["evidence_reference"],
            schema["properties"]["signature"]["properties"]["signer"],
            schema["properties"]["signature"]["properties"]["algorithm"],
            schema["properties"]["signature"]["properties"]["value"],
            schema["properties"]["signature"]["properties"]["trust_root_reference"],
        ]
        for location in locations:
            self.assertEqual(1, location["minLength"])
            self.assertEqual(r"\S", location["pattern"])
        data = valid_manifest()
        data["manifest_id"] = "   "
        with self.assertRaises(ManifestError):
            validate_manifest(data)

    def test_accepts_schema_integer_numbers_and_rejects_booleans(self):
        data = valid_manifest()
        data["artifacts"][0]["mode"] = 365.0
        data["artifacts"][0]["size"] = 1234.0
        self.assertIs(validate_manifest(data), data)
        for field in ("mode", "size"):
            invalid = valid_manifest()
            invalid["artifacts"][0][field] = True
            with self.subTest(field=field), self.assertRaises(ManifestError):
                validate_manifest(invalid)

    def test_rejects_unsupported_fields_at_each_schema_level(self):
        cases = [
            ("manifest", lambda d: d.update({"unexpected": True})),
            ("backend", lambda d: d["backend"].update({"unexpected": True})),
            ("target", lambda d: d["target"].update({"unexpected": True})),
            ("artifact", lambda d: d["artifacts"][0].update({"unexpected": True})),
            ("dependency", lambda d: d["dependency_edges"][0].update({"unexpected": True})),
            ("provenance", lambda d: d["provenance"].update({"unexpected": True})),
            ("signature", lambda d: d["signature"].update({"unexpected": True})),
        ]
        for label, mutate in cases:
            data = valid_manifest()
            mutate(data)
            with self.subTest(level=label), self.assertRaises(ManifestError):
                validate_manifest(data)

    def test_rejects_duplicate_artifact_ids(self):
        data = valid_manifest()
        data["artifacts"][1]["id"] = "runner"
        with self.assertRaises(ManifestError):
            validate_manifest(data)

    def test_rejects_duplicate_paths(self):
        data = valid_manifest()
        data["artifacts"][1]["path"] = data["artifacts"][0]["path"]
        with self.assertRaises(ManifestError):
            validate_manifest(data)

    def test_rejects_path_traversal_and_wildcards(self):
        for path in ("/opt/backend/../runner", "/opt/backend/./runner", "//opt/backend/runner", "/opt//backend/runner", "/opt/backend/runner/", "/", r"/opt\\backend/runner", "/opt/backend/runner?", "/opt/backend/*", "relative/runner"):
            data = valid_manifest()
            data["artifacts"][0]["path"] = path
            with self.subTest(path=path), self.assertRaises(ManifestError):
                validate_manifest(data)

    def test_rejects_unpinned_or_invalid_artifact_digest(self):
        data = valid_manifest()
        data["artifacts"][0]["sha256"] = "A" * 64
        with self.assertRaises(ManifestError):
            validate_manifest(data)

    def test_rejects_non_string_artifact_type_without_type_error(self):
        for value in ([], {}, None, 7):
            data = valid_manifest()
            data["artifacts"][0]["type"] = value
            with self.subTest(value=value), self.assertRaises(ManifestError):
                validate_manifest(data)

    def test_rejects_non_string_dependency_endpoints_without_type_error(self):
        for value in ([], {}, None, 7):
            data = valid_manifest()
            data["dependency_edges"][0]["from"] = value
            with self.subTest(value=value), self.assertRaises(ManifestError):
                validate_manifest(data)

    def test_rejects_unknown_dependency(self):
        data = valid_manifest()
        data["dependency_edges"][0]["to"] = "missing"
        with self.assertRaises(ManifestError):
            validate_manifest(data)

    def test_rejects_dependency_cycle(self):
        data = valid_manifest()
        data["dependency_edges"].append({"from": "runtime", "to": "runner"})
        with self.assertRaises(ManifestError):
            validate_manifest(data)

    def test_accepts_long_dependency_chain_without_recursion(self):
        data = valid_manifest()
        count = 1500
        data["artifacts"] = [
            {"id": f"item-{i}", "path": f"/opt/items/{i}", "type": "data",
             "mode": 0o444, "owner": "root:root", "size": 1, "sha256": "f" * 64}
            for i in range(count)
        ]
        data["dependency_edges"] = [
            {"from": f"item-{i}", "to": f"item-{i + 1}"}
            for i in range(count - 1)
        ]
        self.assertIs(validate_manifest(data), data)

    def test_rejects_excessive_artifact_count(self):
        data = valid_manifest()
        data["artifacts"] = [data["artifacts"][0]] * (_MAX_ARTIFACTS + 1)
        with self.assertRaises(ManifestError):
            validate_manifest(data)

    def test_rejects_excessive_edge_count(self):
        data = valid_manifest()
        data["dependency_edges"] = [{}] * (_MAX_DEPENDENCY_EDGES + 1)
        with self.assertRaises(ManifestError):
            validate_manifest(data)

    def test_rejects_mutating_or_unknown_operations(self):
        data = valid_manifest()
        data["operations"] = ["install"]
        with self.assertRaises(ManifestError):
            validate_manifest(data)

    def test_rejects_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text('{"schema_version":"1.0","schema_version":"1.0"}', encoding="utf-8")
            with self.assertRaises(ManifestError):
                load_manifest(str(path))

    def test_rejects_oversized_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_bytes(b" " * (16 * 1024 * 1024 + 1))
            with self.assertRaises(ManifestError):
                load_manifest(str(path))

    def test_rejects_signature_metadata_missing_fields(self):
        data = valid_manifest()
        del data["signature"]["trust_root_reference"]
        with self.assertRaises(ManifestError):
            validate_manifest(data)

    def test_does_not_claim_signature_verification(self):
        # Structural acceptance is intentionally not cryptographic authentication.
        data = valid_manifest()
        data["signature"]["value"] = "not-cryptographically-checked"
        self.assertIs(validate_manifest(data), data)


if __name__ == "__main__":
    unittest.main()
