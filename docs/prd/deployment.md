# PRD: Production deployment on the Raspberry Pi

- **Status:** Draft, for review before any code.
- **Date:** 2026-12-22
- **Decisions:** [ADR 0008](../adr/0008-compose-service-on-the-pi.md) to
  [ADR 0011](../adr/0011-image-delivery.md).

## 1. Problem

The dashboard runs only on the development machine. It starts Flask's
development server (`app.run`), which is not meant for production. The repository
describes a K3s and Helm deployment that was never validated, and the target
Pi does not run Kubernetes. The project needs a deployment that a reviewer can
read, reproduce and trust.

## 2. Target host (checked 2026-12-22)

Raspberry Pi 4 (3.7 GiB RAM, 1.8 GiB available), Debian 13 arm64, 14 GB free
on the SD card, rootless Docker 29 with Compose v5. It already runs a tech blog
(ports 8000, 8080, 8443) and n8n (127.0.0.1:5678). Host rules come from the
`raspberry-utils` repository: one Compose project per service under
`~/services/<name>/`, pinned images, ports bound to 127.0.0.1 by default,
secrets in a local `.env`, a memory limit, and the same Make targets for every
service.

## 3. Goals

1. The dashboard runs on the Pi under a production WSGI server, restarts on
   failure and at boot, and reports its health.
2. A release is one immutable image and one Gold data version, both traceable
   to a commit, and both can be rolled back in one command.
3. The Pi never downloads the public sources: Gold is built and checked on the
   development machine (housing PRD decision 2).
4. The service cannot starve the blog or n8n, and it is not reachable from
   outside the Pi until exposure is decided.

## 4. Out of scope

Kubernetes; high availability; running the Airflow DAG or the data pipeline on
the Pi; a public URL in the first milestones (see open question 1).

## 5. Requirements

| ID | Requirement |
|---|---|
| R1 | Compose service in `raspberry-utils/services/fr-data-sentinel/`, following its conventions ([ADR 0008](../adr/0008-compose-service-on-the-pi.md)). |
| R2 | gunicorn serves `app.server`; the container runs as a non-root user with a read-only root filesystem, no added capabilities and a health check ([ADR 0009](../adr/0009-production-container.md)). |
| R3 | Gold is shipped as versioned release directories; switching version is atomic and the previous one stays for rollback ([ADR 0010](../adr/0010-gold-data-releases.md)). |
| R4 | The image is pinned by version and digest, never `latest` ([ADR 0011](../adr/0011-image-delivery.md)). |
| R5 | Port 8050 bound to 127.0.0.1; opened with an SSH tunnel until exposure is decided. |
| R6 | `mem_limit` enforced: the kernel memory cgroup is enabled on the Pi (owner decision, 2026-12-22). |
| R7 | CI builds the image and runs it against the demo data, checking `/healthz` and one page, before any release. |
| R8 | The README, the operations guide and the `raspberry-utils` inventory describe the real deployment; the K3s guide is marked as not deployed. |

## 6. Milestones (one PR each)

| Milestone | Repository | Content |
|---|---|---|
| D1 | fr-data-sentinel | This PRD and ADRs 0008 to 0011. |
| D2 | fr-data-sentinel | gunicorn, container hardening, image smoke test in CI. |
| D3 | fr-data-sentinel | Image delivery as decided in ADR 0011 (release workflow, version tags). |
| D4 | raspberry-utils | `services/fr-data-sentinel`: compose, `.env.example`, Makefile (`install`, `update`, `deploy-data`, `rollback-data`, `logs`, `status`, `backup`, `uninstall`, `purge`), inventory. First real deployment. |
| D5 | both | Exposure, as decided in open question 1, with its own ADR. |

## 7. Success measures

- `make status` on the Pi shows the container healthy, the image digest and the
  Gold version; the dashboard answers through the SSH tunnel.
- A Gold update and a rollback each take one command and less than a minute
  of downtime.
- The dashboard stays under its memory limit with the blog and n8n running.

## 8. Open questions for the owner

1. **Exposure.** Who should reach the dashboard? Recommended: the internet
   through a tunnel (Cloudflare Tunnel with your own domain, or Tailscale Funnel
   with a free `*.ts.net` address), so recruiters can open it with HTTPS and no
   router port is opened. Alternatives: only you through an SSH tunnel, or the
   home network.
2. **Image delivery.** The repository is private, so a GitHub-built image needs
   a read-only token on the Pi. Recommended: CI builds and pushes to GitHub
   Container Registry, and the Pi pulls a pinned digest with a `read:packages`
   token in its `.env`. If the repository becomes public, the same flow needs no
   token. Alternative: build the arm64 image on the laptop and stream it over
   SSH (no registry, not reproducible from CI).
3. **K3s chart.** Keep `deploy/helm` and the K3s guide, marked "not deployed",
   or remove them? Recommended: keep them marked, since they show the
   alternative, and remove them if they drift from the real image.
