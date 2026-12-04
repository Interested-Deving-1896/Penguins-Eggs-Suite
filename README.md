# Penguins-Eggs-Suite

**Unified Penguins-Eggs Control Plane and Monorepo**

Penguins-Eggs-Suite is the canonical integration destination for the Penguins-Eggs ecosystem. It brings the command-line and integration foundation, desktop/TUI/web interfaces, product generations, and package-delivery services under one governed repository while preserving their distinct responsibilities and provenance.

## Project portfolio

| Area | Source project | Intended responsibility |
|---|---|---|
| Core / CLI / integrations | [penguins-eggs-integrations](https://github.com/Interested-Deving-1896/penguins-eggs-integrations) | Integration registry, plugins, shared services and CLI-facing orchestration |
| Multi-interface frontend | [eggs-gui](https://github.com/Interested-Deving-1896/eggs-gui) | Go daemon, TUI, desktop and web interface foundations |
| Desktop frontend | [penguins-gui](https://github.com/Interested-Deving-1896/penguins-gui) | Native Go/Fyne desktop workflows |
| Next-generation product | [oa-tools](https://github.com/Interested-Deving-1896/oa-tools) | Successor-generation remastering/product implementation; final mapping governed by migration plan |
| Existing product generation | [penguins-eggs](https://github.com/Interested-Deving-1896/penguins-eggs) | Existing product generation and protected historical branches |
| Native package delivery | [penguins-eggs-repo](https://github.com/Interested-Deving-1896/penguins-eggs-repo) | Native package repositories and distribution channels |
| Ubuntu PPA delivery | [penguins-eggs-ppa](https://github.com/Interested-Deving-1896/penguins-eggs-ppa) | APT/PPA publishing and package-feed operations |

## Repository status

The initial main branch contains the manually created repository's original Initial commit. Work is staged on feat/penguins-eggs-suite-monorepo-foundation. This foundation records source identities, responsibilities, boundaries and migration sequencing; it does not claim that source code or Git histories have already been imported.

## Architecture and migration

- [Architecture](ARCHITECTURE.md)
- [Source repository inventory](SOURCE-REPOSITORIES.md)
- [Migration plan](MIGRATION-PLAN.md)
- [Pinned source manifest](config/source-repositories.json)

## Core principles

1. One governed product/control-plane architecture, with multiple independently testable interfaces.
2. Preserve source history, attribution, licenses, tags, release provenance and upstream relationships wherever technically and legally possible.
3. Keep generation ownership explicit; do not collapse legacy and successor implementations prematurely.
4. Treat package repositories and PPAs as distribution/artifact services, not ordinary source-code directories.
5. Import only after license, secret, binary/LFS, submodule, workflow and build-system preflight.
6. Keep main stable until staged imports and end-to-end validation are reviewed.

## Relationship with FSA

[Fork-Sync-All](https://github.com/Interested-Deving-1896/fork-sync-all) remains the automation/orchestration layer. It should track this repository as a first-class project, validate the source manifest, coordinate safe imports and preserve reviewable PR dependency stacks. FSA does not replace this repository's source-of-truth or authorization boundaries.
