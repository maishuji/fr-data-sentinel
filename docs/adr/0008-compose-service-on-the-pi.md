# ADR 0008: Deploy as a Compose service on the Raspberry Pi, not on K3s

- **Status:** Accepted (2026-12-22)
- **Date:** 2026-12-22
- **Supersedes:** the deployment plan in `deploy/k3s/README.md` (never deployed).

## Context
The repository ships a Helm chart and a K3s guide, never validated. The target
Pi has no Kubernetes; it runs a tech blog and n8n as Docker Compose projects,
following `raspberry-utils` ADR 0001 (one Compose project per service). It has
3.7 GiB of RAM, of which about 1.8 GiB is available.

## Decision
- Production runs as the Compose project `fr-data-sentinel` in
  `~/services/fr-data-sentinel/` on the Pi. Its definition lives in
  `raspberry-utils/services/fr-data-sentinel/`, like every other Pi service.
  This repository owns the image and the application docs.
- Follow the host conventions: pinned image, port bound to 127.0.0.1 (public
  access only through the tunnel, [ADR 0012](0012-public-access-through-cloudflare-tunnel.md)), secrets
  in `.env` (mode 600), `mem_limit`, `restart: unless-stopped`, and the
  standard Make targets.
- The Helm chart and K3s guide stay in the repository marked "not deployed"
  (owner decision, PRD section 8).

## Consequences
- No Kubernetes control plane to run on the Pi (K3s needs about 500 MB of RAM).
- One deployment path, the same as the other Pi services.
- No rolling updates: a new version means a short restart (seconds).

## Alternatives considered
- **K3s with the existing chart:** shows Kubernetes skills, but costs memory on
  a shared 4 GB host, adds a second way of running services there, and the
  chart has never run.
- **systemd and a virtualenv on the host:** breaks the host rule that services
  install nothing outside Docker.
