# Backend workflow-run provenance verification

`scripts/backend_evidence_provenance.py` adds an authenticated, read-only GitHub
Actions run-metadata check after local evidence-content verification.

## Invocation

Supply a GitHub token through the environment; never put it in the evidence
envelope or command-line arguments:

```sh
GITHUB_TOKEN=... python scripts/backend_evidence_provenance.py \
  --registry config/generation-backends.json \
  --envelope path/to/evidence-envelope.json
```

The token must be able to read Actions metadata (`actions:read`) in every
registered backend repository being checked. A fine-grained token or GitHub App
installation token with read-only Actions access is preferred. The Suite
repository's ordinary `GITHUB_TOKEN` does not automatically grant access to
other private repositories. The verifier makes HTTPS GET requests only to the
GitHub REST workflow-run endpoint and does not write to GitHub.

## Acceptance checks

For every declared `test_runs` entry, the verifier checks the canonical run
URL, provider, repository, unique positive run ID, and exact pinned commit.
It then retrieves the run from the GitHub API and requires:

- the run ID and repository identity to match;
- `head_sha` to equal the registry's immutable `source_commit`;
- `head_branch` to equal the registry's `source_ref`;
- the event to be `push` or `workflow_dispatch` (pull-request merge refs are
  intentionally not accepted as proof of the pinned source commit);
- `status=completed` and `conclusion=success`.

API errors, missing access, malformed responses, mismatched identity, incomplete
runs, and unsuccessful runs fail closed. The token is never included in output.

## Trust boundary

This stage verifies that GitHub reports a successful workflow run for the
registered repository, branch, and exact commit. It does **not** prove that a
local evidence file was produced by that run, authenticate an artifact digest,
attest reviewers, verify backend behavior, or qualify a capability.

Accordingly, `workflow_run_provenance_verified` may be true while
`evidence_artifact_binding_verified`, `provenance_authenticated`, and
`capability_promotion` remain false. The assessment remains
`unverified`. A subsequent artifact-binding stage must retrieve and verify
the exact run artifact before any evidence bundle can be considered
provenance-authenticated.

The regression tests use synthetic API payloads and an injected fetch function;
they do not contact GitHub or use credentials.
