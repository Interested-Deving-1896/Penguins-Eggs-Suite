# Real Backend Adapter Qualification Gate

## Status

**No real backend adapter is qualified.** Both generation capability inventories remain
`unverified`; this document defines the evidence required to change that state. It
does not load, import, spawn, or execute either backend.

Pinned source identities in the Suite registry:

| Backend | Source | Immutable revision | Runtime boundary |
|---|---|---|---|
| `next` | `Interested-Deving-1896/oa-tools` | `665afd89b7d77f2c8033654a0ff2a54ddf9005a0` | Go/C; C actions include shell, filesystem and mount operations |
| `legacy` | `Interested-Deving-1896/penguins-eggs` | `6dec057e70b5069e60e3d8330824e9040a773a75` | Node.js 22+/TypeScript/oclif; shared process and filesystem helpers |

## Non-negotiable adapter boundary

1. The Suite selects exactly one backend by registry ID and immutable revision. No
   default, discovery, cross-generation fallback, or implicit source update is allowed.
2. Adapter construction and every operation must be bounded by an explicit request
   schema, operation allowlist, environment profile and timeout/resource policy.
3. No shell command may be assembled from untrusted strings. Prefer argument-vector
   process APIs with fixed executable paths and validated arguments. The next-generation
   C engine's existing `system()` call sites are not an acceptable generic adapter
   transport.
4. Planning must be a pure, deterministic operation. A plan must bind the request,
   backend ID, source repository, immutable revision, capability evidence references,
   environment profile, and explicit side-effect inventory.
5. Runtime execution must remain unavailable unless the operation-specific qualification
   gates below have passed and a separate authorization explicitly permits that run.
6. Secrets, passwords, tokens, private keys, environment dumps and unrestricted backend
   status output must never enter adapter DTOs, logs, plans, events or test snapshots.
7. Failures must be closed, redacted and attributable to a stable error code. Cleanup,
   cancellation, partial completion and rollback behavior must be documented and tested
   before any operation with side effects can be exposed.

## Qualification evidence required for each capability

A capability may move out of `unverified` only when its evidence bundle includes:

- exact source repository and immutable commit, plus hashes of the inspected source files;
- entrypoint-to-implementation trace, including every subprocess, plugin, native call,
  privilege boundary and configuration read;
- complete read/write/delete/network/mount/package/signing/publication side-effect matrix;
- explicit supported distributions, architectures, privilege requirements and dependency
  versions;
- request and response schemas, including strict unknown-field and path validation;
- deterministic dry-run output tested against fixtures;
- positive, negative, malformed-input, timeout, cancellation and partial-failure tests;
- secret-redaction tests and proof that untrusted input cannot reach shell interpolation;
- isolated runtime acceptance evidence for the exact pin, kept separate from ordinary PR CI;
- a documented rollback/recovery procedure and human approval requirement.

A passing schema test, fake adapter test, source-tree inspection, or successful CI workflow
is not a substitute for isolated runtime acceptance. Evidence must identify what was
actually exercised and what was not.

## Current candidate disposition

| Area | Current evidence | Decision |
|---|---|---|
| `adapt` | The pinned Go and TypeScript command entrypoints both attempt four `xrandr` output adjustments; the source audit found no focused cross-generation acceptance tests. | Candidate for a future narrowly scoped, non-privileged fixture/runtime study; **not supported**. |
| `detect` / diagnostics | Next reads `/etc/os-release`; legacy status gathers a broader host-information set. Legacy status historically rendered configured live-user/root passwords; the remediation PR remains separate and unmerged in the audit record. | No shared status adapter. Design an allowlisted DTO and verify the upstream remediation first. |
| `produce` / `remaster` | Next dispatches plan actions into C shell/filesystem/mount primitives; legacy has a distinct Ovary/plugin lifecycle and broader options. | Blocked pending operation-by-operation threat model, side-effect inventory, and isolated tests. |
| `export` | Both generations support remote transfer and optional deletion/cleanup, but use different destinations, transports and configuration. | Blocked; never map by command name or inherit a destination. |
| `config`, `setup`, `install` | Legacy paths can remove configuration, install packages and modify system locations; next installer path is not fully traced in the current audit. | Blocked pending complete distro-specific traces and rollback evidence. |

The source-level findings above are recorded in
[`GENERATION-COMMAND-AUDIT.md`](GENERATION-COMMAND-AUDIT.md). That audit is read-only
evidence at the pins shown above, not a runtime qualification.

## Staged implementation sequence

### Stage A — metadata-only qualification harness

- Keep the existing `MetadataOnlyBackendAdapter` and fake orchestration tests.
- Validate a machine-readable envelope with exact backend ID, source repository and
  immutable revision; evidence references and declared SHA-256 digests; optional
  GitHub Actions run references; and explicit limitations.
- The validator is `scripts/backend_evidence.py`. Example:

  ```sh
  python scripts/backend_evidence.py \
    --registry config/generation-backends.json \
    --envelope evidence-envelope.json
  ```

- The envelope is an intake/consistency record only. The validator does not fetch
  evidence references, recompute their digests, authenticate run URLs, verify reviewer
  identity, or change the capability catalogue.
- Its output always remains `assessment: unverified` and explicitly reports that
  capability promotion, evidence verification, digest recomputation and reviewer
  attestation verification did not occur.
- Reviewer identity is not required while project review requirements are deferred.
  No caller-supplied `reviewed` or `approved` field is accepted as proof.
- Reject evidence for a different backend ID, repository or revision, and reject
  unknown fields or missing limitations.
- Keep `execute` unconditionally unavailable.

### Stage B — one read-only capability at a time

- Start with a narrow diagnostic DTO, not a general command runner.
- Allowlist fields; omit credentials and arbitrary configuration values.
- Use fixtures for parsers and stable output normalization.
- Do not inspect the host from ordinary CI. Any runtime probe must run in a disposable,
  unprivileged environment with an explicit profile and no secrets.
- Do not claim parity until both generations independently pass the same semantic tests.

### Stage C — isolated side-effecting operation qualification

- Treat image composition, remaster, package installation, mount operations, remote
  export, signing and publication as separate capabilities.
- Require disposable VM/guest infrastructure, bounded resources, network policy,
  artifact quarantine, cleanup verification and rollback evidence.
- Keep these tests out of ordinary untrusted pull-request execution.
- Require separate explicit authorization before any real backend process or host/provider
  mutation is run.

## Relationship to the current PR stack

This gate supplements the Suite metadata and fake-orchestration contracts. It does not
change backend registry status, import upstream source histories, resolve licensing,
alter source repositories, execute either backend, create an image, or authorize a merge.
BDFS remains responsible for artifact integrity and storage contracts; the Suite remains
responsible for generation selection and orchestration.
