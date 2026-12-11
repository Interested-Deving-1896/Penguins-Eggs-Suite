# Generational Migration Engine (GME) — Suite Integration

**Status:** integration design; no executable migration adapter or write path is implemented here.

## Responsibility split

The Suite is the cross-generation control plane, not a third generation and not a replacement for the shared GME planner.

| Layer | Owns |
|---|---|
| `penguins-eggs-integrations` | Provider-neutral, versioned adapter descriptors; read-only discovery; compatibility planning; schema and generic fixtures |
| Penguins-Eggs-Suite | Backend registry resolution; explicit source/target selection; authorization and policy; review lifecycle; operation orchestration; consolidated provenance and audit |
| `oa-tools` (`next`) | Next-generation capability declarations, runtime-specific adapter, semantic validation and any approved apply/rollback behavior |
| `penguins-eggs` All-features (`legacy`) | Legacy capability declarations, runtime-specific adapter, semantic validation and any approved apply/rollback behavior |
| Fork-Sync-All | Repository lineage, immutable source pins, import/preflight and CI/workflow orchestration |

The Suite must not import generation internals directly into shared frontends or make either backend depend on the other.

## Immutable inputs

The initial generation registry pins the candidate lineages:

- `next`: `Interested-Deving-1896/oa-tools`, commit `665afd89b7d77f2c8033654a0ff2a54ddf9005a0`
- `legacy`: `Interested-Deving-1896/penguins-eggs`, `all-features` commit `6dec057e70b5069e60e3d8330824e9040a773a75`

These are lineage pins, not proof of capability parity or approval to import/migrate. Update them only through a reviewed registry/source-manifest change. A production consumer must depend on a reviewed immutable release or commit of the shared GME contract; it must not treat an unmerged draft PR as a stable dependency.

## Plan lifecycle

1. **Resolve:** load the registry and require explicit `source_backend_id` and `target_backend_id`; reject unknown IDs, missing pins, ambiguous versions and identical source/target revisions.
2. **Discover:** query each selected backend through the versioned, runtime-neutral backend contract for generation identity, source revision, capabilities and adapter descriptors. Discovery is read-only.
3. **Assess:** call the shared GME planner with the exact source/target identities and descriptor versions. Preserve per-capability semantic level, dependency requirements, platform constraints, side-effect class and evidence references.
4. **Review:** return a stable plan ID, directional compatibility results, conflicts, unsupported/lossy mappings, required manual decisions and a human-readable diff/impact summary. A reverse plan is assessed independently; it is never inferred by reversing a forward mapping.
5. **Authorize:** bind approval to the exact plan ID, source and target pins, adapter versions, requested scope and expiry. A changed input invalidates approval and requires a new review.
6. **Apply (future, separately gated):** only a backend-specific adapter may perform a reviewed transformation. The Suite orchestrates but does not execute arbitrary adapter code itself. Dry-run, preview and planning never write.
7. **Validate and record:** run source/target-specific checks and Suite contract checks; persist provenance, decisions, changed-path inventory, validation evidence and rollback metadata.
8. **Recover:** cancellation and rollback are explicit operations with their own authorization and audit records. Do not claim rollback is available until the relevant backend can demonstrate it.

## Required plan envelope

A future Suite-owned envelope should carry:

- `contract_version`, `plan_id`, `created_at`
- `source_backend_id`, `source_generation`, `source_repository`, `source_revision`
- `target_backend_id`, `target_generation`, `target_repository`, `target_revision`
- `gme_contract_revision` and the complete set of considered `adapter_id` / `adapter_version` values
- `direction`, `capability_results`, evidence references and compatibility classifications
- `required_dependencies`, `environment_constraints`, `side_effects`, conflicts and manual-review decisions
- `authorization_binding` (opaque scoped reference; never a raw token/secret)
- `dry_run`, `approval_state`, `execution_state`, validation results and rollback references

The envelope must be versioned and schema-validated. It must not contain credentials or treat a source branch name alone as immutable provenance.

## Non-negotiable invariants

- Backend selection is explicit. No global default and no silent cross-generation fallback.
- `next` and `legacy` remain independent peers with separate dependency, test, release and maintenance lifecycles.
- Matching command names, file names or export names are not compatibility evidence.
- Unsupported, conditional, partial, lossy or unverified mappings remain blocked or require manual review.
- The shared planner remains read-only and must not import/execute adapter entrypoints.
- No writes during discovery, planning, preview or dry-run.
- No filesystem, partition, bootloader, package-feed, signing, deployment, publication, repository rename or upstream mutation is implied.
- No live migration or destructive operation occurs without a separately reviewed, scoped authorization.

## Test strategy

Before a real pilot:

1. Contract tests for both backend adapters using fake/in-memory backends.
2. Registry tests for explicit selection, missing IDs, stale pins and no-fallback behavior.
3. Determinism tests for identical inputs and adapter-version ambiguity.
4. Directional fixtures for next-to-legacy and legacy-to-next, each independently grounded in implementation evidence.
5. Conflict, partial mapping, unsupported capability, cancellation and authorization-expiry tests.
6. Provenance and plan-invalidation tests when any source/target/adapter revision changes.
7. A disposable, non-production workspace test proving preview has no writes and an explicitly approved apply is scoped, reviewable and recoverable.

Do not mark GME end-to-end complete until these gates pass against immutable source revisions.

## Coordination

Tracked in [Penguins-Eggs-Suite issue #2](https://github.com/Interested-Deving-1896/Penguins-Eggs-Suite/issues/2), with host work in [penguins-eggs#27](https://github.com/Interested-Deving-1896/penguins-eggs/issues/27) and [oa-tools#11](https://github.com/Interested-Deving-1896/oa-tools/issues/11), shared planner [penguins-eggs-integrations#22](https://github.com/Interested-Deving-1896/penguins-eggs-integrations/pull/22), and FSA pilot [fork-sync-all#922](https://github.com/Interested-Deving-1896/fork-sync-all/pull/922).
