# Source Synchronization Integration

**Status:** architecture and source audit only. No sync adapter, remote-write path, credential handling, or live synchronization is implemented in Penguins-Eggs-Suite.

## Purpose and boundary

The two Fork-Sync-All workflows are part of the source-lineage supply chain used by Penguins-Eggs-Suite:

- [GitHub fork synchronization](https://github.com/Interested-Deving-1896/fork-sync-all/actions/workflows/sync-pieroproietti-forks.yml) discovers forks owned by `Interested-Deving-1896` whose GitHub parent belongs to `pieroproietti`, then synchronizes the upstream default branch.
- [GitHub-to-GitLab synchronization](https://github.com/Interested-Deving-1896/fork-sync-all/actions/workflows/sync-pieroproietti-gl-forks.yml) mirrors selected GitHub upstream repositories into GitLab projects, including selected branches, tags and intended release metadata.

These are **source synchronization** operations, not GME migrations. They maintain upstream lineage and downstream source replicas. GME consumes immutable, reviewed source revisions and assesses compatibility between generation backends. A sync event may update a candidate source revision, but it must never silently update a Suite generation pin or trigger a migration.

## Responsibility split

| Component | Responsibility |
|---|---|
| Fork-Sync-All (FSA) | Owns provider-specific sync scripts, schedules, credentials, retries, rate-limit handling and actual GitHub/GitLab writes. |
| Penguins-Eggs-Suite | Owns source inventory, lineage policy, immutable revision records, preview/review/authorization lifecycle, sync evidence, drift reporting and the decision to adopt a new source revision. |
| penguins-eggs-integrations | May provide provider-neutral source/remote descriptors and read-only compatibility/discovery contracts; it must not own FSA credentials or execute privileged sync jobs. |
| Generation backends (`next`, `legacy`) | Consume reviewed immutable revisions; they do not perform cross-provider repository synchronization. |
| GitHub / GitLab | Remain independent remote systems with provider-specific permissions, ref semantics and audit trails. |

## Source-to-target relationships

The GitHub workflow dynamically discovers forks by parent owner. It selects each upstream parent's default branch and targets a branch of the same name in the fork. Its fallback can force-update that target branch to the upstream SHA when GitHub's merge-upstream endpoint does not return a recognized merge type.

The GitLab workflow currently declares two active mappings in its script:

| GitHub source | GitLab project ID | Branches force-updated |
|---|---:|---|
| `pieroproietti/penguins-eggs` | `81413430` | `master`, `develop` |
| `pieroproietti/oa-tools` | `81412997` | `main`, `devel` |

The book repository is documented in the workflow header but is intentionally absent from the active script mapping because it is treated as an inactive, read-only snapshot. The script pushes tags additively and intends to create GitLab Releases for GitHub releases that do not yet exist.

These mappings are an audit snapshot of the FSA source at the revision reviewed for this document. FSA remains the authoritative execution configuration; the Suite must not duplicate credentials or become a second writer.

## Required Suite model

Represent each sync relationship as a versioned source-sync record, separate from the generation-backend registry. A record should include:

- stable `sync_id` and contract/schema version;
- provider and canonical source repository identity;
- destination provider and canonical destination repository identity;
- allowed ref policy (branch allowlist, tag policy, deletion policy);
- sync mode (observe, preview, authorized apply);
- upstream and destination observed commit/ref snapshots;
- source workflow/script revision and execution run identifier;
- credential reference by opaque name only (never token contents);
- last observed result, per-ref outcome and provider response references;
- policy owner, review state, approval scope and expiry;
- whether the resulting revision is eligible for GME source-pin review (default: no).

Do not infer source identity from repository names alone. Record full owner/project identity and provider. Treat branch names as mutable references, not immutable provenance. Record resolved commit SHAs for every adopted revision.

## Safe lifecycle

1. **Inventory:** read FSA workflow/script revisions and declarative mapping configuration. No credentials or writes.
2. **Observe:** read source and destination refs through provider read APIs; record divergence and missing refs.
3. **Preview:** calculate exact ref changes, including force updates, tag additions, release creation and any deletion. Preview must not call write APIs or Git push.
4. **Review:** require a human-readable diff and explicit approval of source, destination, refs, and destructive effects. Approval is bound to the exact preview hash and expires.
5. **Authorize:** FSA receives a scoped authorization reference through its existing GitHub/GitLab secret configuration. Suite does not retrieve, store, print or forward raw tokens.
6. **Apply:** FSA executes the provider-specific operation. Force updates, tag mutation, release creation and deletions must each be independently visible in the plan and policy.
7. **Verify:** re-read destination refs and compare resolved SHAs to the intended source refs; report partial failures honestly.
8. **Adopt:** a separate Suite review updates a generation source pin only after the sync result is verified and source review is complete. Sync success alone never adopts a revision.
9. **Recover:** define provider-specific recovery from captured pre-sync refs. Never claim rollback is possible unless the prior refs are retained and restoration is tested.

## Safety requirements before enabling Suite orchestration

- No implicit sync target discovery that can expand the write scope without review.
- Explicit source/destination mapping and branch allowlists.
- Dry-run must be enforced in the script itself, not merely exposed as a workflow input.
- Preview must be read-only and must not require write credentials.
- Force updates must be separately declared and require exact-ref approval.
- No `--prune`, deletion, tag rewrite, or release mutation unless separately enumerated and authorized.
- Push failures must fail the job and be represented per ref; never swallow errors and report success.
- Verify remote refs after every write.
- Use least-privilege tokens, protected environments where appropriate, and secret redaction.
- Concurrency groups must prevent overlapping writes to the same destination.
- A source-sync event must not automatically dispatch GME apply, generation import, release, deployment or upstream publication.
- Audit records must preserve the workflow run URL, source/destination SHAs, approved preview hash and exact changed refs.

## Current implementation status

The Suite does not yet implement this model. Existing Suite registry/planner code is generation-oriented and intentionally read-only/non-executable. Keep source-sync records in a separate registry and operation family; do not overload `config/generation-backends.json` or the GME operation planner with provider sync semantics.

Related GME architecture: [GME integration](GME-INTEGRATION.md), [generation backend contract](GENERATION-BACKEND-CONTRACT.md), [source command audit](GENERATION-COMMAND-AUDIT.md). FSA owns the workflows linked above.
