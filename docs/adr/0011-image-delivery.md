# ADR 0011: Image delivery to the Pi

- **Status:** Proposed, pending owner decision (PRD open question 2)
- **Date:** 2026-12-22

## Context
The Pi is arm64. The repository is private, so an image in GitHub Container
Registry (GHCR) is private too, unless the repository becomes public.

## Options
1. **CI builds, GHCR hosts (recommended).** A release workflow builds the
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
To be recorded once the owner chooses.

## Consequences (option 1)
- Every running image maps to a commit and a CI run.
- The token expires and must be rotated; its scope cannot push or read code.
