# Penguins-Eggs-Suite Architecture

## Product intent

Create one canonical monorepo and control plane for the Penguins-Eggs ecosystem. The Suite coordinates core remastering functionality, integrations, user interfaces, generation transitions and distribution channels without erasing the identity or provenance of contributing projects.

## Logical target layout

This is a target architecture, not a claim that source files have already been moved. Each imported source first lands in its own history-preserving component root; later internal decomposition is a separate reviewed refactor.

```text
Penguins-Eggs-Suite/
  core/penguins-eggs-integrations/   # Core/CLI and integrations source root
  frontend/eggs-gui/                 # Daemon, TUI, desktop and web source root
  frontend/desktop/penguins-gui/     # Native Go/Fyne desktop source root
  products/generations/next/         # oa-tools source lineage
  products/generations/legacy/       # penguins-eggs source lineage
  distribution/native-repositories/ # Native package feed source/config
  distribution/ubuntu-ppa/           # Ubuntu PPA feed source/config
  contracts/
  docs/
  tests/
  tools/
```

Exact paths will be refined after source-tree, build and dependency audits. The two GUI projects must be assimilated by capability, not by blindly copying one over the other. Preserve the Fyne workflows in penguins-gui while evaluating the broader daemon/TUI/desktop/web architecture in eggs-gui. The initial import roots keep the original project trees intact so their Git histories and internal structure remain traceable.

## Component boundaries

### Core and CLI

The requested Core/CLI foundation is penguins-eggs-integrations. Audit its command entrypoints, integration/plugin catalog, services, API boundaries, package scripts and tests before separating core runtime from optional integrations.

### Frontends

All frontends should consume stable, versioned contracts. Business logic belongs in shared core services, not duplicated across GUI clients. Define explicit contracts for CLI invocation, daemon lifecycle, request/response and event streams, authorization, privileged operations, progress, stdout/stderr and cancellation. Preserve both GUI projects' working workflows and tests during assimilation.

### Product generations

Treat oa-tools and penguins-eggs as distinct source lineages until the Generational Migration Engine (GME) records and validates the final mapping. Preserve the existing all-features branch and historical snapshot. Do not rename, delete, rewrite or push to upstream pieroproietti as part of this foundation.

### Distribution

penguins-eggs-repo and penguins-eggs-ppa are distribution surfaces. Their large package/artifact payloads must not be copied wholesale into the source monorepo. Integrate publishing logic, repository metadata contracts, signing/key handling and feed configuration after security review. Keep generated packages and signed metadata in their intended distribution channels.

## Source history and licensing

Every import must pin an immutable source commit and record canonical URL, branch/tag, license and notices, submodules, Git LFS closure, generated/binary classification, secret-scan results, workflow permissions, build/test commands and baseline results. Use a history-preserving import method where feasible. Never represent a file copy as history preservation. Reconcile duplicate paths and licenses before combining trees.

## Governance

- main remains stable; migration work begins on feature branches.
- Each source component has an explicit owner and import record.
- Source updates are revision-pinned and reviewable.
- Upstream/downstream synchronization remains proposal-based until tests, authorization and mirror safety gates pass.
- No destructive force-push, source deletion, release replacement or upstream publication is part of this migration by default.
