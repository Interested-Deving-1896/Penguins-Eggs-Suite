# Backend evidence artifact binding

`scripts/backend_evidence_artifact_binding.py` is the artifact-origin stage
following workflow-run provenance verification.

## Binding manifest

The manifest binds every evidence reference in an unverified evidence envelope
to one artifact attached to one of the envelope's verified workflow runs:

```json
{
  "schema_version": "1.0",
  "evidence_id": "example-evidence-001",
  "backend_id": "next",
  "source_repository": "owner/backend",
  "source_revision": "<full immutable commit>",
  "bindings": [
    {
      "run_id": 123456,
      "artifact_id": 789012,
      "artifact_name": "backend-ci-evidence",
      "archive_path": "reports/test-report.json",
      "evidence_reference": "reports/test-report.json",
      "evidence_sha256": "<lowercase SHA-256>"
    }
  ]
}
```

Every evidence entry must have exactly one binding. Each run ID must already be
present in the envelope's test-run list and pass the authenticated repository,
branch, exact-commit, event, and successful-completion checks.

## Invocation

Use a read-only token with Actions read access to the backend repository:

```sh
GITHUB_TOKEN=... python scripts/backend_evidence_artifact_binding.py \
  --registry config/generation-backends.json \
  --envelope path/to/evidence-envelope.json \
  --bindings path/to/artifact-bindings.json
```

The verifier retrieves artifact metadata from the GitHub API, requires a
non-expired artifact with a SHA-256 archive digest, downloads the artifact ZIP,
and verifies the archive bytes against GitHub's digest. It then validates ZIP
member paths and file types, rejects symlinks and traversal, enforces archive
and uncompressed-size limits, and recomputes the selected evidence file digest.
The GitHub token is not forwarded to the signed HTTPS storage redirect.

## Trust boundary

A successful result establishes that each declared evidence file's bytes match
a file inside a non-expired artifact attached to a successful workflow run for
the exact registered repository, branch, and immutable commit. The run and
artifact metadata are obtained through authenticated, read-only GitHub API
requests.

The result still does **not** attest reviewers, qualify backend capabilities,
or authorize runtime execution. `reviewer_attestation_verified` and
`capability_promotion` remain false and `assessment` remains
`unverified`. The token must have `actions:read` access to the private
backend repository; no token is stored in the manifest or repository.

Regression tests use synthetic ZIP archives and injected API responses. They
do not contact GitHub or access real backend artifacts.
