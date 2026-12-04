# Source Repository Inventory

This inventory records the seven source projects explicitly requested for Penguins-Eggs-Suite. Immutable revisions and per-source license evidence are pinned in `config/source-repositories.json`.

| Source | Suite role | Import treatment |
|---|---|---|
| [penguins-eggs-integrations](https://github.com/Interested-Deving-1896/penguins-eggs-integrations) | Core/CLI and integrations | History-preserving source import candidate; audit integration catalog and FSA coupling |
| [eggs-gui](https://github.com/Interested-Deving-1896/eggs-gui) | Multi-interface frontend | Preserve daemon, TUI, desktop and web capabilities |
| [penguins-gui](https://github.com/Interested-Deving-1896/penguins-gui) | Native desktop frontend | Assimilate Fyne workflows without feature loss |
| [oa-tools](https://github.com/Interested-Deving-1896/oa-tools) | Next-generation product backend | Preserve source lineage and implement a Suite backend adapter |
| [penguins-eggs](https://github.com/Interested-Deving-1896/penguins-eggs) | Legacy product backend | Protect All-features history and retain an independently usable backend |
| [penguins-eggs-repo](https://github.com/Interested-Deving-1896/penguins-eggs-repo) | Native package distribution | Integrate feed metadata/tooling; do not bulk-import package artifacts |
| [penguins-eggs-ppa](https://github.com/Interested-Deving-1896/penguins-eggs-ppa) | Ubuntu PPA distribution | Integrate publishing/feed tooling; do not bulk-import package pool artifacts or signing material |

## Audit observations

- The destination's manually created initial commit remains on `main`; migration work is isolated on a feature branch.
- The next and legacy product generations are peer backends managed by the Suite, not source trees to merge into one another.
- The two GUI repositories have different architectures and feature scopes; complete license, dependency and capability-parity checks are required before import.
- The package repository and PPA are artifact-oriented distribution surfaces. Connect them through manifests, feed configuration and publication tooling rather than importing package payloads as application source.
- Initial root-license evidence is summarized in [License Review](LICENSE-REVIEW.md). All sources remain blocked from import pending the full provenance, dependency, notices and license review recorded there.

## Initial non-goals

- Deleting or archiving any source repository.
- Rewriting source histories or changing default branches.
- Replacing upstream pieroproietti repositories.
- Bulk-copying package binaries, signed metadata, keys or generated artifacts.
- Declaring the two GUI projects merged before a capability-by-capability parity audit.
