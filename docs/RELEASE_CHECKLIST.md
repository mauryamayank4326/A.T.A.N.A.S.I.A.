
# M.A.U.R.Y.A. v1.0.0 Release Checklist

Checked items below were verified locally on 2026-12-11. Unchecked items
remain release gates; a passing local check does not replace release review
or CI approval.

## 1. Repository

- [x] Release branch reviewed.
- [x] Working tree clean after the release-preparation commit.
- [x] No accidental environment or local database files in tracked release assets.
- [x] No credentials found by Gitleaks in the worktree or 174-commit history.
- [x] No obvious debug hooks found in application or test code.
- [x] All local release-preparation changes committed.

## 2. Code Quality

- [x] Ruff passes.
- [x] Python compilation passes.
- [x] Full pytest suite passes (`pytest -v`: 456 passed in 20.89s on 2026-12-11).
- [x] No unresolved critical test failures in the local test run.
- [x] Database tests pass.
- [x] E2E tests pass.

## 3. Security

- [x] Input validation reviewed.
- [x] Outbound destination restrictions reviewed.
- [x] Redirect handling reviewed.
- [x] Secret handling reviewed.
- [x] Security regression suite passes (69 passed).
- [x] CSV export sanitization tested.
- [x] Error responses reviewed.
- [x] Active probing authorization documented.

## 4. Database

- [x] Schema and ORM consistency checked.
- [x] Transaction behavior tested (18 database/integration tests passed).
- [x] Rollback behavior tested.
- [x] SQLite WAL configuration verified.
- [x] Backup and restore procedure documented.

## 5. Docker

- [x] Docker image builds (`maurya:release-candidate`).
- [x] Application runs as non-root (`maurya` image user).
- [x] Health check passes on the release-candidate image.
- [x] Persistent storage verified across container removal/recreation using a disposable volume.
- [x] Compose configuration validates.
- [ ] Container logs reviewed.

## 6. Documentation

- [x] README reviewed.
- [x] Architecture reviewed.
- [x] API reference verified.
- [x] Database reference verified.
- [x] Security documentation verified.
- [x] Deployment instructions tested.
- [x] Changelog reconciled with implementation boundaries.

## 7. Release

- [x] Day48 pytest exit-code-1 failure investigated and resolved: workflow-level `MAURYA_` settings overrode `Settings` defaults; removed in `a122a00`, with follow-up CI passing on `11f9976`.
- [x] CI workflows pass for preparation commit `3454434`: [CI run](https://github.com/mauryamayank4326/A.T.A.N.A.S.I.A./actions/runs/48719971661) and [Docker Build run](https://github.com/mauryamayank4326/A.T.A.N.A.S.I.A./actions/runs/48719971602). Require passing checks on the latest release-branch commit before tagging.
- [ ] Release policy requires successful CI before a version tag is created; the release workflow does not run pytest.
- [x] `actions/checkout@v7` compatibility verified by successful CI on the current workflow baseline.
- [ ] Third-party action versions are reviewed and pinned to verified commit SHAs where required.
- [x] Release workflow reviewed; it is tag-triggered and publishes the version tag and mutable `latest` image tag.
- [x] Release version updated to 1.0.0 in project and runtime metadata.
- [x] Release commit reviewed.
- [ ] Release branch merged to the default branch.
- [ ] v1.0.0 tag created.
- [ ] Release artifacts built.
- [ ] Deployment references the version tag or image digest, not the mutable `latest` tag.
- [ ] Repository and organization policies allow GHCR package publishing.
- [ ] GHCR package visibility and access permissions are verified.
- [ ] GitHub Release published.
- [ ] Published artifacts verified.

## Final Approval

Release status:

- [ ] Approved
- [x] Blocked

Release owner:
Release date: Not released
Release branch: `release/v1.0.0`, pushed at preparation commit `3454434`; awaiting PR merge.
Git tag: Not created.
Container image: `maurya:release-candidate` built and health/storage-tested locally; not published.
Known limitations: The release branch is pushed but not merged. GitHub CLI is blocked by snap/AppArmor confinement and the browser is signed out, so the PR cannot be created or merged here. Required CI/tag policy, branch protection, GHCR publishing policy/visibility, tag, and publication remain unverified or incomplete.
