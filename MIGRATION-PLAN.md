# Monorepo Migration Plan

## Phase 0 — Destination and provenance baseline

- [x] Confirm the manually created Suite repository and inspect its initial history.
- [x] Create an isolated feature branch from the original main.
- [x] Record the seven requested source repositories and immutable source revisions.
- [ ] Align this foundation with FSA monorepo-import manifest/preflight work.

## Phase 1 — Read-only source audit

Record each source tree, branches/tags, recent history, license/notices, submodules, LFS usage, build/test workflows, generated files, releases, open PRs and downstream mirrors. Audit core/CLI entrypoints and plugin contracts; compare GUI capabilities and protocols; establish GME generation lineage; and classify distribution artifacts and signing boundaries.

## Phase 2 — Monorepo foundation

Establish contribution, security, license and release policies; validate the source manifest; define shared API/CLI/event contracts; and add root build/test orchestration without disabling source-specific workflows.

## Phase 3 — Core/CLI import

Import penguins-eggs-integrations with source history and notices preserved. Separate stable core runtime/CLI from optional integration packages, preserve tests, and keep upstream synchronization reviewable.

## Phase 4 — Frontend assimilation

Import eggs-gui and penguins-gui histories independently. Build a feature/architecture matrix, consolidate shared contracts and SDKs, retain Fyne workflows and daemon/TUI/web capabilities, and run CLI-to-daemon-to-frontend end-to-end tests.

## Phase 5 — Product generations

Coordinate with FSA GME and the integrations repository generation registry. Preserve both histories and the all-features snapshot. Map successor/legacy responsibilities before moving paths. Do not rename, delete, rewrite or publish upstream changes without a separately reviewed migration decision.

## Phase 6 — Distribution integration

Integrate feed definitions, package metadata validation and publication tooling. Keep package artifacts, private signing material and generated indexes outside application source. Add reproducible feed verification and signing-key safety checks.

## Phase 7 — End-to-end acceptance

Build and test CLI, core services, TUI, desktop and web; verify authorization and privileged-operation boundaries; validate supported distro/package workflows; confirm provenance, licenses, SBOMs, release manifests and rollback procedures. Release only after required checks pass.

## Safety gates

No destructive source changes, force pushes, source deletion, release replacement, upstream pieroproietti writes or live package publication are authorized by this migration foundation. Keep imports reviewable and reversible; record blockers explicitly rather than marking incomplete work complete.
