# ADR 0011: Image delivery to the Pi

- **Status:** Accepted (owner decision, 2026-12-22)
- **Date:** 2026-12-22

## Context
The Pi is arm64. When this record was written the repository was private, so
an image in GitHub Container Registry (GHCR) would have been private too. The
owner made the repository public on 2026-12-22.

## Options
1. **CI builds, GHCR hosts, token on the Pi** (recommended while the
   repository was private). A release workflow builds the
   arm64 image (Buildx with QEMU), labels it with the commit (OCI labels), tags
   it with the version and the commit SHA, and pushes it to GHCR. The Pi pulls
   the image pinned by digest, with a classic token limited to `read:packages`
   in `~/services/fr-data-sentinel/.env`.
2. **Same flow with a public repository.** No token on the Pi; the image and
   its source are public, which suits the portfolio goal.
3. **Build on the laptop.** `docker buildx build --platform linux/arm64`, then
   `docker save | ssh pi docker load`. No registry and no token, but the image
   is built from a local working tree, not reproducibly from CI.

## Decision
Option 2. A release workflow builds the arm64 image (Buildx with QEMU) when a
`v*` tag is pushed. It adds OCI labels with the source repository and the
commit, tags the image with the version and the commit SHA, and pushes it to
`ghcr.io/maishuji/fr-data-sentinel` with the workflow's `GITHUB_TOKEN`
(`packages: write` for that job only). The Pi pulls the image by version and
digest, with no credentials. After the first push, check that the package is
public; if not, make it public once in the package settings.

## Implementation notes (D3, 2026-12-23)
- [`.github/workflows/release.yml`](../../.github/workflows/release.yml) runs
  on tags `vX.Y.Z` on GitHub's native arm64 runner (`ubuntu-24.04-arm`), so
  QEMU is not needed.
- It uses plain `docker` commands rather than third-party actions. It checks
  the tag against `pyproject.toml`, smoke-tests the exact image, then pushes
  it. `packages: write` is granted to that job only.
- Only `linux/arm64` is published; the run summary gives the digest to pin.

## Consequences
- Every running image maps to a tag, a commit and a CI run.
- No token to store, rotate or leak on the Pi.
- The image is public, like the source; it must never contain data or
  secrets. Gold is mounted at runtime ([ADR 0010](0010-gold-data-releases.md)).
- Building arm64 under QEMU is slow (several minutes) but runs only on
  release. GitHub's native arm64 runners (`ubuntu-24.04-arm`), free for
  public repositories, avoid QEMU; D3 picks one of the two.
