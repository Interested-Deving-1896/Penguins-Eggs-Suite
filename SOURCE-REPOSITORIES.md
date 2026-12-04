# Source Repository Inventory

This inventory records the seven source projects explicitly requested for Penguins-Eggs-Suite. Revisions are pinned in config/source-repositories.json.

| Source | Suite role | Import treatment |
|---|---|---|
| [penguins-eggs-integrations](https://github.com/Interested-Deving-1896/penguins-eggs-integrations) | Core/CLI and integrations | History-preserving source import candidate; audit integration catalog and FSA coupling |
| [eggs-gui](https://github.com/Interested-Deving-1896/eggs-gui) | Multi-interface frontend | Preserve daemon, TUI, desktop and web capabilities |
| [penguins-gui](https://github.com/Interested-Deving-1896/penguins-gui) | Native desktop frontend | Assimilate Fyne workflows without feature loss |
| [oa-tools](https://github.com/Interested-Deving-1896/oa-tools) | Successor-generation product lineage | Coordinate with GME and agreed generation migration |
| [penguins-eggs](https://github.com/Interested-Deving-1896/penguins-eggs) | Existing product generation | Protect all-features history and legacy capabilities |
| [penguins-eggs-repo](https://github.com/Interested-Deving-1896/penguins-eggs-repo) | Native package distribution | Integrate feed metadata/tooling; do not bulk-import multi-gigabyte package artifacts |
| [penguins-eggs-ppa](https://github.com/Interested-Deving-1896/penguins-eggs-ppa) | Ubuntu PPA distribution | Integrate publishing/feed tooling; do not bulk-import package pool artifacts or signing material |

## Audit observations

- The destination currently has only its manually created initial commit and a single main branch.
- penguins-eggs-integrations and oa-tools report MIT licensing.
- penguins-eggs reports NOASSERTION in GitHub license metadata; license review is required before copying code.
- The package repository and PPA are very large artifact-oriented repositories. Connect them through manifests, feed configuration and publication tooling rather than importing package payloads as application source.
- The GUI repositories have different architectures and feature scopes; complete license and dependency checks are required before import.

## Initial non-goals

- Deleting or archiving any source repository.
- Rewriting source histories or changing default branches.
- Replacing upstream pieroproietti repositories.
- Bulk-copying package binaries, signed metadata, keys or generated artifacts.
- Declaring the two GUI projects merged before a capability-by-capability parity audit.
