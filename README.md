# Penguins-Eggs-Suite

**Unified Penguins-Eggs Control Plane and Monorepo**

Penguins-Eggs-Suite is the canonical integration destination and control plane for the Penguins-Eggs ecosystem. It brings the command-line and integration foundation, desktop/TUI/web interfaces, two independently selectable product-generation backends, and package-delivery services under one governed repository while preserving their distinct responsibilities and provenance.

## Project portfolio

| Area | Source project | Intended responsibility |
|---|---|---|
| Core / CLI / integrations | [penguins-eggs-integrations](https://github.com/Interested-Deving-1896/penguins-eggs-integrations) | Integration registry, plugins, shared services and CLI-facing orchestration |
| Multi-interface frontend | [eggs-gui](https://github.com/Interested-Deving-1896/eggs-gui) | Go daemon, TUI, desktop and web interface foundations |
| Desktop frontend | [penguins-gui](https://github.com/Interested-Deving-1896/penguins-gui) | Native Go/Fyne desktop workflows |
| Next-generation backend | [oa-tools](https://github.com/Interested-Deving-1896/oa-tools) | Forward-development Penguins-Eggs generation, independently built and released |
| Legacy backend | [penguins-eggs](https://github.com/Interested-Deving-1896/penguins-eggs) | Maintained All-features generation, independently built and released |
| Native package delivery | [penguins-eggs-repo](https://github.com/Interested-Deving-1896/penguins-eggs-repo) | Native package repositories and distribution channels |
| Ubuntu PPA delivery | [penguins-eggs-ppa](https://github.com/Interested-Deving-1896/penguins-eggs-ppa) | APT/PPA publishing and package-feed operations |

## Two backends, one Suite

The Suite manages both generations through a shared, versioned backend contract. The next and legacy backends remain independent implementations: neither is nested inside the other, neither silently replaces the other, and each retains its own source history, dependencies, compatibility, tests and release lifecycle. Frontends and automation select a backend explicitly and show which generation is active. No Suite-wide default is assumed until a compatibility-based policy is reviewed.

See [Generation Backend Contract](docs/GENERATION-BACKEND-CONTRACT.md) and [Architecture](ARCHITECTURE.md).

## Repository status

The initial main branch contains the manually created repository's original Initial commit. Work is staged on feat/penguins-eggs-suite-monorepo-foundation. This foundation records source identities, responsibilities, boundaries and migration sequencing; it does not claim that source code or Git histories have already been imported.

## Architecture and migration

- [Architecture](ARCHITECTURE.md)
- [Generation Backend Contract](docs/GENERATION-BACKEND-CONTRACT.md)
- [Source repository inventory](SOURCE-REPOSITORIES.md)
- [Initial license review](LICENSE-REVIEW.md)
- [Migration plan](MIGRATION-PLAN.md)
- [Pinned code-source import manifest](config/source-repositories.json)
- [External distribution-feed registry](config/distribution-feeds.json)
- [Distribution-feed registry schema](schema/distribution-feeds.schema.json)
- [Source submodule audit](SOURCE-SUBMODULE-AUDIT.md)
- [Generation backend registry](config/generation-backends.json)
- [Backend registry schema](schema/generation-backend-registry.schema.json)
- [Backend wire-envelope schema](schema/generation-backend-envelope.schema.json)

## Core principles

1. One governed Suite control plane, with independently testable backends and interfaces.
2. Preserve source history, attribution, licenses, tags, release provenance and upstream relationships wherever technically and legally possible.
3. Keep next and legacy generation ownership explicit; do not collapse their implementations.
4. Treat package repositories and PPAs as distribution/artifact services, not ordinary source-code directories.
5. Import only after license, secret, binary/LFS, submodule, workflow and build-system preflight.
6. Keep main stable until staged imports and end-to-end validation are reviewed.

## Relationship with FSA

[Fork-Sync-All](https://github.com/Interested-Deving-1896/fork-sync-all) remains the automation/orchestration layer. It should track this repository as a first-class project, validate the source manifest, coordinate safe imports and preserve reviewable PR dependency stacks. FSA does not replace this repository's source-of-truth or authorization boundaries.
