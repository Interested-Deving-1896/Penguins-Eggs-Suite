# Generation Backend Contract (proposed v1)

## Purpose

Define the boundary through which Penguins-Eggs-Suite discovers, selects and operates the next-generation and legacy Penguins-Eggs implementations. This is a proposed interface specification, not an assertion that runtime adapters have already been implemented.

The Suite is the host/control plane. Each generation is a peer backend. A backend must not require the other generation to be installed or running.

## Registered backends

| ID | Generation | Source lineage | Initial landing root |
|---|---|---|---|
| `next` | Next-generation | `Interested-Deving-1896/oa-tools`, `main` | `products/generations/next` |
| `legacy` | Legacy | `Interested-Deving-1896/penguins-eggs`, `all-features` | `products/generations/legacy` |

Immutable source commits and license-review evidence remain recorded in `config/source-repositories.json`. The machine-readable Suite registry is `config/generation-backends.json`.

## Contract principles

1. **Explicit identity:** every request names a backend ID; every response and event reports the backend ID and backend version.
2. **No implicit fallback:** if the selected backend is absent, incompatible or unhealthy, return a typed error. Never transparently run the other generation.
3. **Independent lifecycle:** each backend owns its dependencies, build/test commands, supported platforms, compatibility matrix and release cadence.
4. **Stable host boundary:** frontends and Suite orchestration use this contract rather than importing generation internals.
5. **Capability negotiation:** callers inspect advertised capabilities and versions before offering operations.
6. **Least privilege:** privileged operations require explicit authorization and auditable execution; adapters do not receive ambient credentials.
7. **Provenance:** operation results identify backend ID, backend version, source revision and relevant environment profile.
8. **Reversible evolution:** version the contract and support an explicit compatibility window before removing fields or capabilities.

## Required adapter operations

The initial adapter interface should provide equivalent operations regardless of whether the implementation is an in-process library, CLI subprocess or daemon connection:

| Operation | Expected behavior |
|---|---|
| `describe()` | Return backend ID, generation, implementation version, source revision and contract compatibility |
| `capabilities()` | Return a machine-readable capability list with per-capability constraints |
| `validate_environment(context)` | Validate host OS, architecture, privileges, dependencies and requested profile without mutating the host |
| `plan(operation)` | Produce a reviewable execution plan, including side effects and required privileges |
| `execute(plan, authorization)` | Execute only an approved plan and stream structured progress/results |
| `cancel(operation_id)` | Request cancellation and report whether cancellation was accepted/completed |
| `health()` | Report readiness and actionable diagnostics without leaking secrets |
| `events(operation_id)` | Emit structured lifecycle, progress, warning and error events |

An adapter may expose additional generation-specific capabilities, but they must be namespaced and must not be misrepresented as portable capabilities.

## Common request and result envelope

Every operation request should carry:

- `contract_version`
- `backend_id`
- `operation_id` (unique per invocation)
- `operation` and validated parameters
- `environment_profile`
- `authorization_context` (scoped reference, never a raw secret)
- `dry_run` where supported

Every result/event should carry:

- `contract_version`
- `backend_id` and backend implementation version
- `source_revision`
- `operation_id`
- `status` and timestamp
- structured `progress`, `warnings`, `errors` and artifact references as applicable

Use the versioned schemas [generation-backend-registry.schema.json](../schema/generation-backend-registry.schema.json) and [generation-backend-envelope.schema.json](../schema/generation-backend-envelope.schema.json) for registry and wire-payload validation. The runtime loader must also enforce cross-field constraints (for example, that any configured default matches a registered backend ID). The schema must reject unknown backend IDs, unsupported contract versions and malformed authorization references.

## Generation selection

- The caller chooses `next` or `legacy` explicitly.
- The Suite may remember a user preference, but the resolved backend must be displayed before consequential operations.
- Automation must pin the backend ID and compatible version; it must not rely on an implicit global default.
- A future default may be proposed only after both backends have independently passed acceptance tests and the policy is reviewed.
- Migration between generations is an explicit data/configuration migration, never an automatic backend swap.

## Frontend requirements

CLI, TUI, desktop and web clients should share the same selection semantics. They must display the active backend, expose its capabilities and compatibility warnings, and preserve backend identity in logs and support bundles. A frontend must not infer backend identity from a binary name or directory layout.

## Test and acceptance requirements

For each backend independently:

- adapter contract conformance tests;
- source-specific unit, integration and build tests;
- environment validation and unsupported-platform tests;
- authorization, cancellation and secret-redaction tests;
- dry-run versus execution behavior tests;
- structured event and provenance tests.

For the Suite as a whole:

- both backends can be discovered and selected in the same installation;
- each frontend can address each supported backend through the contract;
- missing/incompatible backend produces an explicit error and never falls back;
- concurrent operations are isolated by backend and operation ID;
- backend-specific releases do not break the other backend;
- distribution metadata records generation ID, backend version and source revision.

## Implementation status

The read-only Python registry loader and explicit backend resolver are now implemented in `scripts/backend_registry.py`. It validates registry versioning, explicit-selection policy, unique backend IDs, immutable source revisions, repository identities, safe mount paths and independent lifecycle declarations. It refuses missing or unknown backend IDs and never chooses a default or silently falls back. Regression tests cover both registered generation records and invalid-selection/configuration cases.

This is a narrow control-plane foundation, not a complete runtime adapter. Backend discovery, capability negotiation, environment validation, operation planning/execution, cancellation, health/events, UI selectors and backend conformance remain follow-on work. No adapter entrypoint is imported or executed by the registry loader.

## Read-only capability discovery status

The Suite now includes `config/backend-capabilities.json` and the read-only validator/query layer in `scripts/capability_registry.py`. The catalogue covers both registered generations and pins each inventory to the exact source revision already recorded in the backend registry. It starts with empty, `unverified` inventories: empty means **unknown**, not unsupported.

Capability declarations use the statuses `supported`, `partial`, `unsupported` or `unverified`. Any non-unverified claim must include at least one evidence reference whose source revision exactly matches the backend pin. The loader rejects stale evidence, duplicate capability IDs, unknown backends and mismatched source pins. It only validates declared metadata; it does not inspect a checkout, invoke a CLI, import an adapter or infer support from matching names.

The regression suite covers explicit backend selection, unknown-versus-unsupported semantics, revision binding, evidence requirements, stale evidence and duplicate declarations. This establishes an evidence gate, not a completed capability inventory: both generations still require source-tree and test audits before any capability can be marked supported or unsupported.

## Read-only operation planning status

The Suite now has a deterministic proposal builder in `scripts/operation_planner.py`. It requires an explicit registered backend, operation ID and normalized operation name; accepts only JSON-object parameters; binds the proposal to the selected backend's immutable source revision; and computes a stable SHA-256 plan identity from canonical JSON inputs. The generated envelope is always `dry_run: true`, `execution_allowed: false`, `review_required: true`, with capability support marked `unverified` and side effects marked `not-assessed`. It does not import adapters, inspect or mutate the host, execute commands, or infer that an operation is supported. Regression tests cover determinism, backend binding, validation and non-executability.

This is a deterministic request/proposal foundation only. Environment validation, capability evidence, side-effect analysis, authorization, plan approval, adapter invocation, progress/events, cancellation, rollback and execution remain unimplemented and must be added as separately reviewed stages.


## Source-level command audit status

The first focused source audit is documented in [GENERATION-COMMAND-AUDIT.md](GENERATION-COMMAND-AUDIT.md). It traces representative next/legacy command paths and records their runtime boundaries, privileges, filesystem/mount effects, remote export/cleanup effects and test-evidence gaps. The audit confirms that command-name overlap is not sufficient to claim parity. It also identifies the next-generation C shell/mount engine as a high-impact execution boundary requiring strict plan validation and explicit authorization. This is source inspection only; no runtime tests were run and no operations were executed. Accordingly, `backend-capabilities.json` remains empty and unverified for both generations.


## Implemented metadata-only adapter boundary (2026-12-12)

`scripts/backend_adapter_contract.py` now provides a small reference adapter surface for explicit backend discovery, pinned identity description, capability retrieval, environment-validation status, and deterministic dry-run planning. It is deliberately metadata-only:

- It does not import, spawn, or connect to `oa-tools` or `penguins-eggs`.
- Environment validation reports `unverified`; it performs no host inspection and no writes.
- Plans remain `dry_run: true` and `execution_allowed: false`.
- `execute()` always raises `ExecutionUnavailable`, even when an authorization payload is supplied.
- `cancel()` and `events()` remain unavailable until runtime adapters exist.
- Health reports `not-connected`, not ready.

This is a safe host-side boundary and conformance baseline, **not** a generation runtime adapter and not evidence of functional parity. Both backend capability inventories remain empty/unverified. Generation-specific adapters still require independent source tracing, reviewed process/API boundaries, scoped authorization, host-side conformance tests, rollback design and explicit acceptance.
