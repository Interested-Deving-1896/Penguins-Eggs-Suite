# Penguins-Eggs-Suite Architecture

## Product intent

Create one canonical monorepo and control plane for the Penguins-Eggs ecosystem. The Suite coordinates core remastering functionality, integrations, user interfaces, product generations and distribution channels without erasing the identity or provenance of contributing projects.

## Logical target layout

This is a target architecture, not a claim that source files have already been moved. Each imported source first lands in its own history-preserving component root; later internal decomposition is a separate reviewed refactor.

```text
Penguins-Eggs-Suite/
  core/penguins-eggs-integrations/   # Core/CLI and integrations source root
  frontend/eggs-gui/                 # Daemon, TUI, desktop and web source root
  frontend/desktop/penguins-gui/     # Native Go/Fyne desktop source root
  products/generations/next/         # oa-tools source lineage / next backend
  products/generations/legacy/       # penguins-eggs All-features / legacy backend
  distribution/feeds/                # External feed definitions and verification tooling only
  contracts/
  docs/
  tests/
  tools/
```

Exact paths will be refined after source-tree, build and dependency audits. The two GUI projects must be assimilated by capability, not by blindly copying one over the other. Preserve the Fyne workflows in penguins-gui while evaluating the broader daemon/TUI/desktop/web architecture in eggs-gui. The initial import roots keep the original project trees intact so their Git histories and internal structure remain traceable.

## Product generations are first-class backends

Both Penguins-Eggs generations are first-class, independently selectable backends managed by the Suite:

- **Next-generation backend** — the `oa-tools` source lineage, initially staged at `products/generations/next`.
- **Legacy backend** — the existing `penguins-eggs` All-features lineage, initially staged at `products/generations/legacy`.

The Suite is the host/control plane; neither generation is the host for the other. Each backend retains its own source history, dependency graph, build/test pipeline, compatibility envelope, release versioning and maintenance lifecycle. The Suite must not merge their source trees into one implementation or make one backend a runtime dependency of the other.

A generation registry will give each backend a stable identifier (`next` or `legacy`), source provenance, supported capabilities, compatibility metadata and lifecycle state. Frontends and automation should target a versioned Suite contract and select a backend explicitly. Selection must be visible and deterministic; do not silently fall back to a different generation when a requested backend is unavailable. A Suite-wide default remains unset until a separately reviewed policy establishes one.

The backend contract is proposed in [Generation Backend Contract](docs/GENERATION-BACKEND-CONTRACT.md). Its initial adapter boundary covers discovery, capability reporting, environment validation, operation planning/execution, cancellation, health/version reporting and structured progress/events. Backend-specific behavior remains behind each adapter; shared UI and orchestration must not assume implementation details from either generation.

The legacy backend remains usable and maintained as its own generation, not merely a migration archive. The next backend remains the forward-development lineage. GME coordinates lineage and migration metadata but does not collapse the two backends.

The generations also have different implementation boundaries: the legacy All-features line is Node.js/TypeScript with oclif, while the next-generation oa-tools line uses a C workhorse and Go orchestration. The Suite contract must therefore be runtime-neutral and adapters must use explicit process/API/CLI boundaries; do not assume shared language internals or bulk-copy legacy TypeScript into the next generation. Port capabilities by behavior, compatibility classification and tests. The separate oa-tools GME port inventory PR #13 remains draft and is not proof of full feature parity; keep generation capabilities marked partial/unsupported until verified against the exact pinned revisions.

## Component boundaries

### Core and CLI

The requested Core/CLI foundation is penguins-eggs-integrations. Audit its command entrypoints, integration/plugin catalog, services, API boundaries, package scripts and tests before separating core runtime from optional integrations. The Suite-level backend manager belongs above both product generations and invokes them through the versioned contract.

### Frontends

All frontends should consume stable, versioned contracts. Business logic belongs in shared core services, not duplicated across GUI clients. Define explicit contracts for CLI invocation, daemon lifecycle, request/response and event streams, authorization, privileged operations, progress, stdout/stderr and cancellation. Preserve both GUI projects' working workflows and tests during assimilation. Frontends must expose generation selection and clearly identify the active backend.

### Distribution

penguins-eggs-repo and penguins-eggs-ppa are distribution surfaces. Their large package/artifact payloads must not be copied wholesale into the source monorepo. Integrate publishing logic, repository metadata contracts, signing/key handling and feed configuration after security review. Keep generated packages and signed metadata in their intended distribution channels. Package/release metadata must identify the originating backend generation and version.

## Source history and licensing

Every import must pin an immutable source commit and record canonical URL, branch/tag, license and notices, submodules, Git LFS closure, generated/binary classification, secret-scan results, workflow permissions, build/test commands and baseline results. Use a history-preserving import method where feasible. Never represent a file copy as history preservation. Reconcile duplicate paths and licenses before combining trees.

## Governance

- main remains stable; migration work begins on feature branches.
- Each source component has an explicit owner and import record.
- Source updates are revision-pinned and reviewable.
- Upstream/downstream synchronization remains proposal-based until tests, authorization and mirror safety gates pass.
- No destructive force-push, source deletion, release replacement or upstream publication is part of this migration by default.
