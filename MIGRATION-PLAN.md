# Monorepo Migration Plan

## Phase 0 — Destination and provenance baseline

- [x] Confirm the manually created Suite repository and inspect its initial history.
- [x] Create an isolated feature branch from the original main.
- [x] Record five code-source candidates and two separately pinned external distribution feeds.
- [x] Inventory legacy gitlinks and eggs-gui submodule declarations; record unresolved dependency closure.
- [ ] Align this foundation with FSA monorepo-import manifest/preflight work.

## Phase 1 — Read-only source audit

Record each source tree, branches/tags, recent history, license/notices, submodules, LFS usage, build/test workflows, generated files, releases, open PRs and downstream mirrors. Reconcile every declared submodule with its exact gitlink commit. Resolve eggs-gui's root README/package identity discrepancy and the legacy LICENSE/package.json license mismatch. Keep native package and PPA repositories in the external feed registry, not in the source-import manifest. Audit core/CLI entrypoints and plugin contracts; compare GUI capabilities and protocols; establish GME generation lineage; and classify distribution artifacts and signing boundaries.

## Phase 2 — Monorepo foundation and backend contract

Establish contribution, security, license and release policies; validate the source manifest; define the versioned Suite backend contract and generation registry; and add root build/test orchestration without disabling source-specific workflows. Register both generations as independent backends. Do not set a global default until compatibility and support evidence justify a reviewed policy.

## Phase 3 — Core/CLI import

Import penguins-eggs-integrations with source history and notices preserved. Separate stable core runtime/CLI from optional integration packages, preserve tests, and keep upstream synchronization reviewable. Implement the Suite backend manager above the generation adapters, not inside either generation.

## Phase 4 — Frontend assimilation

Import eggs-gui and penguins-gui histories independently. Build a feature/architecture matrix, consolidate shared contracts and SDKs, retain Fyne workflows and daemon/TUI/web capabilities, and run CLI-to-daemon-to-frontend end-to-end tests. Add explicit backend selection and active-generation visibility to each supported frontend.

## Phase 5 — Product generation backends

Coordinate with FSA GME and the integrations repository generation registry. Preserve the intended downstream naming transition separately: current oa-tools becomes the next-generation penguins-eggs identity, and current penguins-eggs All-features becomes penguins-eggs-legacy only after a complete reference/permission/mirror audit. Keep the protected all-features branch and its preservation snapshot unchanged. Do not write to pieroproietti upstreams in this phase. Import `oa-tools` as the next-generation backend and the `penguins-eggs` All-features lineage as the legacy backend, preserving both histories and the all-features snapshot. Implement independent adapters against the Suite contract using runtime-neutral process/API/CLI boundaries; the legacy Node.js/TypeScript + oclif implementation must not be bulk-copied into the next-generation C/Go architecture. Validate each backend separately and through the same frontend/control-plane workflows. Use capability-by-capability mapping; matching command names are not proof of parity. Keep their dependency graphs, release lifecycles and compatibility matrices independent. Do not silently switch generations or treat legacy as an archive. Do not rename, delete, rewrite or publish upstream changes without a separately reviewed migration decision.

## Phase 6 — Distribution integration

Integrate the separate external feed registry, package metadata validation and publication tooling. Keep package artifacts, signing material, public trust anchors and generated indexes outside application source; verify key fingerprints and rotation policy before relying on a feed. Add reproducible feed verification and signing-key safety checks. Ensure each package/release record identifies its backend generation and source version.

## Phase 7 — End-to-end acceptance

Build and test each backend independently; exercise backend discovery/selection, CLI, core services, TUI, desktop and web; verify authorization and privileged-operation boundaries; validate supported distro/package workflows; confirm provenance, licenses, SBOMs, release manifests and rollback procedures. Test unavailable-backend and incompatible-environment behavior, including explicit errors and no implicit cross-generation fallback. Release only after required checks pass.

## Safety gates

No destructive source changes, force pushes, source deletion, release replacement, upstream pieroproietti writes or live package publication are authorized by this migration foundation. Keep imports reviewable and reversible; record blockers explicitly rather than marking incomplete work complete.


## Current implementation status (2026-12-12)

| Workstream | State | Evidence / remaining gate |
|---|---|---|
| Destination and isolated branch | Complete | Original `main` commit remains unchanged; work stays on the feature branch |
| FSA immutable identity alignment | Implemented and CI-checked | `docs/FSA-IDENTITY-ALIGNMENT.md`; pinned FSA registry; Suite CI #47 |
| Source and submodule inventory | Snapshot recorded | 15 legacy gitlinks resolved; six pins are diverged/unrelated to current default branches; see `config/legacy-submodule-provenance.json` |
| License and dependency closure | Blocked / partial | Root and nested license evidence recorded; copyright, file-level notices, third-party dependency closure and eggs-gui package identity still require review |
| Feed cryptographic verification | Partial | Native feed InRelease has a good GPG signature against its published key, but owner/fingerprint trust and revocation status are unverified; PPA key is empty and its Packages index is zero bytes |
| Backend contract and registry | Implemented as proposal | Explicit next/legacy backends, no default, pinned source revisions |
| Adapter boundary | Metadata-only baseline implemented | Discovery, capability retrieval and dry-run planning only; execution/cancel/events unavailable; no generation runtime adapters |
| History-preserving source imports | Not started | Wait for provenance/license/dependency clearance and FSA preflight |
| GUI assimilation | Not started | eggs-gui package identity and unpinned integration content; penguins-gui licensing unresolved |
| Runtime end-to-end acceptance | Not started | No actual backend execution, CLI/frontend integration, host tests, rollback or release validation |

The latest Suite workflow [run #47](https://github.com/Interested-Deving-1896/Penguins-Eggs-Suite/actions/runs/49044855085) passed the complete checked-in Python regression suite, Suite registry validation and FSA identity alignment. These checks validate the control-plane metadata and safety boundaries; they do not constitute backend runtime or migration end-to-end acceptance.

### Safe implementation boundary

The Suite currently has no generation-specific runtime adapter. The metadata-only adapter intentionally refuses execution, and the existing command audit identifies shell execution, mounts, filesystem writes, package installation and remote deletion in generation commands. Do not bypass that boundary to make a demo appear end-to-end. The next safe engineering step is to finish the provenance/rights gates and then implement one reviewed, low-risk operation at a time with exact revision-bound tests and explicit authorization semantics.
