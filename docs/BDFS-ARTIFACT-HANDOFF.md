# BDFS Artifact Handoff Contract

## Ownership and pinned source

BDFS owns artifact storage and byte-integrity verification. Penguins-Eggs-Suite
owns generation selection and orchestration. This consumer contract is aligned
to BDFS Linux Imaging Engine PR #275 at
`Interested-Deving-1896/btrfs-dwarfs-framework@110ffd1b760d72243c10789127a533f0388c2e15`,
including `schemas/bdfs/linux-imaging-artifact.schema.json`.

The Suite consumer is `scripts/bdfs_artifact_contract.py`. It validates the
record's strict metadata shape and binds backend identity to
`config/generation-backends.json`. It does not import BDFS or execute its
verifier. The BDFS PR is still draft/unmerged; this is a pinned draft-contract
integration, not a claim that the contract is already present on BDFS main.

## Handoff rules

- Require BDFS schema version `1.0.0`, strict known fields, canonical absolute
  artifact path metadata, non-negative byte size, lowercase SHA-256, and
  `read_only: true`.
- Require source project, generation and immutable revision.
- When a record identifies `oa-tools` or `penguins-eggs`, require the matching
  Suite backend ID and exact immutable backend revision. Reject stale revisions
  and generation mismatches.
- Do not infer provenance from filenames, artifact extensions, or command names.
- Treat BDFS validation state and evidence strings as caller-supplied metadata.
  A declared `pass` does not establish that the verifier ran or that its output
  is authentic.
- Keep assessment `unverified`; the Suite does not recompute SHA-256, open the
  artifact path, authenticate provenance, establish bootability, or qualify a
  backend.
- No path is read, created, copied, mounted, deleted, exported, or published.
  No backend or host process is started.

## Result semantics

A successful call returns `metadata-valid`, not `verified`. It explicitly
sets `byte_integrity_verified: false`, `provenance_authenticated: false`,
`execution_allowed: false`, and `writes_performed: false`. BDFS's independent
read-only verifier remains the authority for comparing a record's declared
size and digest with the bytes at the record path. Even that digest check does
not prove authenticity, bootability, safety, or deployment readiness.


## Verifier-result handoff

The Suite also exposes `validate_bdfs_verifier_result(record, result, registry)`
to check a caller-supplied BDFS verifier result against the artifact record. It
requires the exact result fields emitted by BDFS and compares the artifact ID,
path, byte size, and SHA-256. It rejects mismatches, unexpected fields, and
results that do not explicitly declare a read-only, no-write verification.

A successful comparison returns `claim-consistent`, not `verified`. The
result is still untrusted: Suite does not execute BDFS, authenticate the
result's origin, or independently read/re-hash the artifact. The output
therefore keeps `assessment: unverified`,
`verifier_claim_authenticated: false`, and
`byte_integrity_verified: false`. This catches handoff mismatches without
turning a caller-supplied JSON object into proof.

## Tests

The fixture suite checks next/legacy immutable pin binding, stale revision and
generation rejection, strict fields, read-only declaration, canonical path
metadata, digest syntax, validation-claim non-promotion, and input immutability.
It also checks exact verifier-result fields, artifact identity/byte-metadata
matching, strict read-only/no-write claims, and rejection of mismatched or
augmented result objects. Tests use synthetic records only; they do not access
an artifact path or invoke the BDFS verifier.
