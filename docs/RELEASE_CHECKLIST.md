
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
- [x] Container logs reviewed on 2026-12-11; live Compose API/proxy logs contained no tracebacks, errors, warnings, or 5xx responses, and the proxy health endpoint returned `status=ok` with the database connected.

## 6. Documentation

- [x] README reviewed.
- [x] Architecture reviewed.
- [x] API reference verified.
- [x] Database reference verified.
- [x] Security documentation verified.
- [x] Deployment instructions tested.
- [x] Changelog reconciled with implementation boundaries.

## 7. Release

- [x] Day48 pytest exit-code-1 failure investigated and resolved.
- [x] CI workflows pass for preparation commit `3454434`; latest release-branch CI remains a pre-tag gate.
- [x] Release policy requires successful CI before tag creation.
- [x] Third-party actions are pinned to verified commit SHAs.
- [x] Release workflow is tag-triggered and publishes only the version tag.
- [x] Release version is 1.0.0 in project and runtime metadata.
- [x] Release branch was merged to `main` via PR #54.
- [x] `v1.0.0` annotated tag was created and pushed to `origin`.
- [x] Local release artifact was built and verified.
- [x] Deployment is pinned to `ghcr.io/mauryamayank4326/maurya:v1.0.0`.
- [ ] Repository and organization policies allow GHCR package publishing.
- [ ] GHCR package visibility and access permissions are verified.
- [ ] GitHub Release published.
- [ ] Published artifacts verified.

## Checked Release Remarks

- **CI recovery:** The workflow-level `MAURYA_` settings override was removed in `a122a00`; follow-up CI passed on `11f9976`. Preparation commit `3454434` also passed CI and Docker Build runs.
- **Action pins:** `actions/checkout` `3d3c42e5...`, `actions/setup-python` `6d4fd22b...`, `docker/setup-buildx-action` `f87e5991...`, `docker/login-action` `c94ce9fb...`, and `docker/build-push-action` `c3c9e263...` are pinned.
- **Release state:** `release/v1.0.0` merged to `main` at `e255182` through PR #54. Annotated tag `v1.0.0` resolves to that commit.
- **Local artifact:** Docker image `ghcr.io/mauryamayank4326/maurya:v1.0.0` builds locally with image ID `sha256:3c9da8e916806b817bd5f68bc14c1e96482bcdd0aa11cfeb785fd1cb8da4d615`.
- **Deployment:** Compose is pinned to the corrected GHCR version tag and is healthy; the `/api/v1/health` endpoint reports `status=ok` with the database connected.

## Unchecked Release Remarks

- **GHCR publishing policy:** The owner `mauryamayank4326` is a personal account, and no organization policy context is available. The workflow requests `packages: write`, but the last tag-triggered run failed at “Build and publish container” after login. The invalid repository-name tag was corrected to `ghcr.io/mauryamayank4326/maurya:v1.0.0`; repository policy and a successful rerun still require authenticated verification.
- **GHCR visibility and access:** Anonymous checks for `v1.0.0` returned `401`/`404`. Package visibility and access settings require authenticated GitHub access, so no public package is currently verifiable.
- **GitHub Release:** The API returned `404` for a `v1.0.0` release. Release run `48811630546` failed before “Generate release notes,” so no release was published by automation.
- **Published artifacts:** The GitHub Release API returned `404`, and anonymous GHCR manifest checks returned `401`/`404`. No published container image or release asset could therefore be verified.

## Final Approval

Release status:

- [ ] Approved
- [x] Blocked

Approval reason: Release publication and verification are incomplete. Authentication and package/settings access could not be completed in this environment, and run `48811630546` did not publish the container or GitHub Release. No final approval should be granted until a successful authenticated rerun and artifact verification are completed.

Release owner:
Release date: Not released
Release branch: `release/v1.0.0`, pushed at preparation commit `3454434`; merged to `main` via PR #54 at merge commit `e255182`.
Git tag: `v1.0.0` created and pushed to `origin` at merge commit `e255182`.
Container image: `ghcr.io/mauryamayank4326/maurya:v1.0.0` built and deployment-tested locally; image ID `sha256:3c9da8e916806b817bd5f68bc14c1e96482bcdd0aa11cfeb785fd1cb8da4d615`. Live Compose deployment is healthy and responds `status=ok`. Not published.
Known limitations: GitHub CLI is blocked by snap/AppArmor confinement and no authenticated GitHub token is available, so authenticated GHCR settings, package verification, GitHub Release publication, and final approval require the release owner.
