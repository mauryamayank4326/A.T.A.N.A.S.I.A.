
# M.A.U.R.Y.A. Release Process

## Release Versioning Policy

M.A.U.R.Y.A. follows Semantic Versioning in `MAJOR.MINOR.PATCH` form:

| Component | Meaning | Example |
| --- | --- | --- |
| MAJOR | Incompatible API or architecture change | `2.0.0` |
| MINOR | Backward-compatible feature | `1.1.0` |
| PATCH | Backward-compatible fix | `1.0.1` |

The first stable release is proposed as **v1.0.0**, titled
**M.A.U.R.Y.A. Initial Stable Release**. It is not published yet.

- Release channel: Stable
- Container registry: GitHub Container Registry (GHCR)
- Source tag: `v1.0.0`

## 1. Prepare the Release Branch

Start from the reviewed integration branch.

```bash
git status
git switch main
git pull --ff-only
git switch -c release/v1.0.0
```

Use the repository's actual integration branch if it is not named main.

## 2. Run Quality Checks

```bash
ruff check app tests
python -m compileall -q app tests
pytest -v
```

## 3. Validate Docker

```bash
docker build -t maurya:release-candidate .
docker compose config
```

## 4. Review Changes

```bash
git diff --check
git status
git diff
```

## 5. Prepare Version Metadata

For the proposed first stable release, set the authoritative project version
to 1.0.0. Keep runtime version metadata in sync.

Update `CHANGELOG.md` and release documentation. Keep the release marked
unreleased until the source tag and published artifacts have been verified.

## 6. Commit Release Preparation

```bash
git add pyproject.toml CHANGELOG.md docs/
git commit -m "release(project): prepare M.A.U.R.Y.A. v1.0.0"
```

## 7. Merge and Tag

Before creating a version tag, require successful CI for the exact release
commit. The CI and Docker Build workflows run on `release/**` pushes, but this
release workflow is tag-triggered and does not run pytest. Use a repository
ruleset or other release policy to prevent tagging before required checks pass.

Verify `actions/checkout@v7` against the current runner and repository. Review
third-party action versions and pin them to verified commit SHAs if required by
the repository's supply-chain policy.

After the release branch is reviewed and merged and required CI has passed:

```bash
git switch main
git pull --ff-only
git tag -a v1.0.0 -m "M.A.U.R.Y.A. v1.0.0"
git push origin v1.0.0
```

## 8. Verify Release

The final release inventory includes:

| Artifact | Purpose |
| --- | --- |
| Git tag `v1.0.0` | Identifies the released source. |
| GitHub Release | Provides release notes and source references. |
| Docker image | Provides the deployable application. |
| `CHANGELOG.md` | Records version history. |
| `README.md` | Introduces the project. |
| `docs/` | Provides technical documentation. |
| CI results | Provide verification evidence. |

The workflow publishes both the version tag and mutable `latest` image tag.
Deploy using the version tag or image digest when immutable references are
required. Confirm repository and organization policies allow GHCR publishing,
then verify package visibility and access permissions.

Do not include `.env`, `.env.compose`, local databases, private keys, or real
provider credentials in release assets. Inspect the release asset list before
publishing.

Check:

- Tag points to the intended commit.
- Release workflow completes.
- GitHub Release contains the correct notes.
- All artifacts in the inventory above are present or linked as appropriate.
- No prohibited configuration, database, key, or credential files are attached.
- Container image is available if publishing is enabled.
- Application starts from the released image.

Never tag or publish a release while required
verification checks remain failing.
