# Offline artifact-manifest validator

Status: **implemented structural validator; no cryptographic or artifact verification**.

`scripts/backend_artifact_manifest.py` validates a strict UTF-8 JSON manifest's
shape, immutable source identity, target image digest, read-only operation
allowlist, artifact path/type/mode/owner/size/digest fields, unique IDs and
paths, dependency references, acyclic dependency graph, provenance metadata,
and signature metadata presence. Duplicate JSON keys and non-standard JSON
constants are rejected.

Run the focused tests with:

```sh
python -m unittest discover -s tests -p 'test_backend_artifact_manifest.py'
```

## Deliberate limits

This is an offline structural contract validator. It does **not** verify
cryptographic signatures, trust roots, artifact bytes on disk, ownership or
permissions in a guest, source-to-binary reproducibility, loader behavior,
dependency completeness, or VM isolation. The signature fields are required
metadata only and must not be treated as authenticated. A trusted signature
verifier and artifact-store verifier remain separate required components.

The manifest is not wired into the process supervisor and cannot authorize or
enable a real backend. Existing VM acceptance, OS isolation, immutable-store,
pathname race, provenance/licensing, and operation-authorization gates remain
in force.
