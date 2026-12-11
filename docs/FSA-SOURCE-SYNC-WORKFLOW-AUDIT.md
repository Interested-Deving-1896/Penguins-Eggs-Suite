# FSA Source Synchronization Workflow Audit

**Audit scope:** read-only review of the two workflow definitions and their referenced shell scripts on the FSA `main` branch at the time of inspection. No workflow was dispatched and no GitHub or GitLab repository refs were changed by this audit.

## Reviewed source files

| File | Reviewed blob |
|---|---|
| `.github/workflows/sync-pieroproietti-forks.yml` | `c671b79fc320a58190a01500ffe9fc8711cf4b45` |
| `scripts/sync-pieroproietti-forks.sh` | `3df680a7b455e9a5a3c2c65c8e7c818f921a6ea4` |
| `.github/workflows/sync-pieroproietti-gl-forks.yml` | `efff212e040afc4fc0245daa7a16d91f89f5de74` |
| `scripts/sync-pieroproietti-gl-forks.sh` | `0adb063b7cd95ee8d2550b22621bb0c601427779` |

## Workflow A — GitHub fork synchronization

Workflow: [sync-pieroproietti-forks.yml](https://github.com/Interested-Deving-1896/fork-sync-all/blob/main/.github/workflows/sync-pieroproietti-forks.yml)

Script: [sync-pieroproietti-forks.sh](https://github.com/Interested-Deving-1896/fork-sync-all/blob/main/scripts/sync-pieroproietti-forks.sh)

### Observed behavior

- Scheduled daily at 01:07 UTC; can also be manually dispatched.
- Enumerates forks owned by `GITHUB_OWNER` and filters for parent owner `pieroproietti`.
- Uses the upstream parent's default branch name as the destination branch name.
- Attempts GitHub's `merge-upstream` endpoint first.
- If the response does not contain a recognized `merge_type`, attempts a force update of the destination fork branch to the upstream branch SHA.
- The script contains `DRY_RUN` and `REPO_FILTER` handling.

### Findings requiring remediation

1. **Manual inputs are not wired to the script.** The workflow declares `repo_filter`, `dry_run` and `upstream_user`, but its step hardcodes `UPSTREAM_USER: pieroproietti` and does not pass `DRY_RUN` or `REPO_FILTER`. As written, a manually selected dry run or repository filter is not honored by the script.
2. **Force-reset is an automatic fallback.** Any unrecognized/failed merge-upstream response can lead to a force update. This can discard commits unique to the destination branch. The action is not separately previewed or approved per repository/ref.
3. **The workflow permission declaration is not the full effective authorization boundary.** It declares `contents: read`, while the script uses the `SYNC_TOKEN` secret for API calls that perform writes. The effective scope of that PAT must be audited in GitHub settings; it cannot be inferred from the workflow's `permissions` block.
4. **The script reports a partial time-budget exit but exits zero.** A run can stop before all candidates are processed while its process exit status remains successful. Downstream consumers must inspect the summary, not only the job conclusion.
5. **The script increments its processed counter before applying the repository-name filter.** The displayed processed count can therefore include candidates that were filtered out.

### Required changes before Suite-controlled apply

- Wire each dispatch input into the corresponding environment variable and validate it.
- Make dry-run the default for any Suite preview and ensure no write API is called in that mode.
- Remove automatic force-reset fallback from ordinary sync; emit a divergence/conflict result requiring explicit per-ref authorization.
- Distinguish complete, partial, skipped, failed and timed-out outcomes with nonzero exit for incomplete/failed runs.
- Report the exact candidate set and exact destination refs before apply.
- Confirm PAT least privilege and restrict the token to the intended repositories.

## Workflow B — GitHub-to-GitLab synchronization

Workflow: [sync-pieroproietti-gl-forks.yml](https://github.com/Interested-Deving-1896/fork-sync-all/blob/main/.github/workflows/sync-pieroproietti-gl-forks.yml)

Script: [sync-pieroproietti-gl-forks.sh](https://github.com/Interested-Deving-1896/fork-sync-all/blob/main/scripts/sync-pieroproietti-gl-forks.sh)

### Observed behavior

- Scheduled daily at 02:15 UTC; can also be manually dispatched.
- Uses `SYNC_TOKEN` for GitHub API access and `GITLAB_TOKEN` for GitLab operations.
- The script currently has two active GitHub-to-GitLab project mappings:
  - `pieroproietti/penguins-eggs` → GitLab project `81413430`, branches `master develop`.
  - `pieroproietti/oa-tools` → GitLab project `81412997`, branches `main devel`.
- The book repository is mentioned in the workflow header but omitted from the active script mapping, with a comment that it is an inactive read-only snapshot.
- Clones GitHub repositories as mirrors, pushes tags, force-updates the listed branches, and attempts to create GitLab Releases for GitHub releases.

### Findings requiring remediation

1. **The dry-run input is ineffective.** The workflow exports `DRY_RUN`, but the script never checks it before executing `git push` or issuing GitLab release-creation POST requests. A manually requested dry run can still write to GitLab.
2. **Branch updates are forced.** Each configured branch is pushed using a leading `+` refspec. Destination-only commits on those branches can be overwritten.
3. **Push errors are suppressed.** Tag and branch push pipelines end with `|| true`; failures can be hidden while the repository is still counted as synced.
4. **Release-creation environment is not fully exported.** The embedded Python process reads `GL_API`, `GL_PID`, `GH_PATH` and `EXISTING_TAGS` from its environment, but the shell script assigns these as ordinary shell variables and only prefixes the Python invocation with `GH_RELEASES_JSON`. Unless independently exported, those values are absent from Python's environment. This makes the release-creation path likely to construct an invalid endpoint and lose the existing-tag set. Verify with a fixture-based test.
5. **The GitLab token is broad by design.** The script comment requests `api + write_repository`. The actual configured token scopes and project access must be checked in GitLab; the workflow itself does not constrain the token to the two listed project IDs.
6. **The workflow's rate-limit guard is string-based.** The job is skipped only when `inputs.rate_limit_rerun == 'true'`; ensure the rerun workflow passes this exact string and that scheduled/manual paths behave as intended.
7. **No post-push verification is performed.** The script does not re-read remote branch/tag SHAs and compare them to the intended source refs before reporting completion.

### Required changes before Suite-controlled apply

- Implement a true no-write dry-run path and test it by asserting no push or release POST is attempted.
- Make destination branch force updates a separately authorized policy, with divergence reporting and exact-ref approvals.
- Preserve and report every Git command/API exit status; fail incomplete operations.
- Export and validate the release API context explicitly; add tests for existing and missing release tags.
- Scope GitLab credentials to the intended projects and minimum necessary operations.
- Verify every destination ref after push and distinguish partial from complete success.

## Integration disposition

**Do not dispatch either workflow as part of Suite integration at this stage.** The audit is static and read-only. The GitHub workflow's manual safety inputs are disconnected, and the GitLab workflow's dry-run is not enforced. Both workflows should remain FSA-owned execution mechanisms until their safety defects are fixed and independently tested.

The Suite can safely proceed with:
- a read-only inventory of the workflows and mappings;
- source/destination ref observation;
- deterministic preview plans with no write capability;
- policy and approval schemas;
- evidence capture and source-pin review.

It must not store provider tokens, invoke a workflow with write credentials, or auto-adopt synced revisions. See [Source Synchronization Integration](SOURCE-SYNCHRONIZATION-INTEGRATION.md).
