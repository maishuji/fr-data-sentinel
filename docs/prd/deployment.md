# PRD: Production deployment on the Raspberry Pi

- **Status:** Delivered on 2026-12-23 (section 9); owner decisions recorded
  on 2026-12-22 (section 8).
- **Date:** 2026-12-22
- **Decisions:** [ADR 0008](../adr/0008-compose-service-on-the-pi.md) to
  [ADR 0012](../adr/0012-public-access-through-cloudflare-tunnel.md).

## 1. Problem

The dashboard runs only on the development machine. It starts Flask's
development server (`app.run`), which is not meant for production. The repository
describes a K3s and Helm deployment that was never validated, and the target
Pi does not run Kubernetes. The project needs a deployment that a reviewer can
read, reproduce and trust.

## 2. Target host (checked 2026-12-22)

Raspberry Pi 4 (3.7 GiB RAM, 1.8 GiB available), Debian 13 arm64, 14 GB free
on the SD card, rootless Docker 29 with Compose v5. It already runs a tech blog
and n8n. Host rules come from the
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
4. The service cannot starve the blog or n8n, and it is never reachable from
   the LAN.
5. Recruiters can open it at `https://data.qcartier.dev` without an account,
   and no router port is opened.

## 4. Out of scope

Kubernetes; high availability; running the Airflow DAG or the data pipeline on
the Pi.

## 5. Requirements

| ID | Requirement |
|---|---|
| R1 | Compose service in `raspberry-utils/services/fr-data-sentinel/`, following its conventions ([ADR 0008](../adr/0008-compose-service-on-the-pi.md)). |
| R2 | gunicorn serves `app.server`; the container runs as a non-root user with a read-only root filesystem, no added capabilities and a health check ([ADR 0009](../adr/0009-production-container.md)). |
| R3 | Gold is shipped as versioned release directories; switching version is atomic and the previous one stays for rollback ([ADR 0010](../adr/0010-gold-data-releases.md)). |
| R4 | The image is built by CI, published on GHCR, and pinned by version and digest, never `latest` ([ADR 0011](../adr/0011-image-delivery.md)). |
| R5 | Port 8050 bound to 127.0.0.1 only; public traffic arrives through the Cloudflare Tunnel on the Docker network `tunnel`; `/metrics` is never public ([ADR 0012](../adr/0012-public-access-through-cloudflare-tunnel.md)). |
| R6 | `mem_limit` enforced: the kernel memory cgroup is enabled on the Pi (owner decision, 2026-12-22). |
| R7 | CI builds the image and runs it against the demo data, checking `/healthz` and one page, before any release. |
| R8 | The README, the operations guide and the `raspberry-utils` inventory describe the real deployment; the K3s guide is marked as not deployed. |

## 6. Milestones (one PR each)

| Milestone | Repository | Content |
|---|---|---|
| D1 | fr-data-sentinel | This PRD and ADRs 0008 to 0012. |
| D2 | fr-data-sentinel | gunicorn, container hardening, `/metrics` switched off by an environment setting, image smoke test in CI. |
| D3 | fr-data-sentinel | Image delivery as decided in ADR 0011 (release workflow, version tags). |
| D4 | raspberry-utils | `services/fr-data-sentinel`: compose, `.env.example`, Makefile (`install`, `update`, `deploy-data`, `rollback-data`, `logs`, `status`, `backup`, `uninstall`, `purge`), inventory. First real deployment. |
| D5 | Cloudflare, raspberry-utils | Public hostname `data.qcartier.dev` and the WAF rule for `/metrics` ([ADR 0012](../adr/0012-public-access-through-cloudflare-tunnel.md)); the Cloudflare Tunnel guide and inventory updated. |

## 7. Success measures

- `make status` on the Pi shows the container healthy, the image digest and the
  Gold version.
- `https://data.qcartier.dev` opens from a phone on mobile data, and
  `https://data.qcartier.dev/metrics` is blocked.
- A Gold update and a rollback each take one command and less than a minute
  of downtime.
- The dashboard stays under its memory limit with the blog and n8n running.

## 8. Owner decisions (2026-12-22)

1. **Exposure:** the internet, through a Cloudflare Tunnel on the owner's
   domain, at `https://data.qcartier.dev`. No router port is opened
   ([ADR 0012](../adr/0012-public-access-through-cloudflare-tunnel.md)). The
   domain and the tunnel connector were set up the same day, in
   `raspberry-utils`.
2. **Image delivery:** the repository is public since 2026-12-22, so CI
   publishes the image to GitHub Container Registry and the Pi pulls it with
   no token ([ADR 0011](../adr/0011-image-delivery.md), option 2).
3. **K3s chart:** kept and marked "not deployed", as recommended. It is removed
   if it drifts from the real image.

## 9. Delivery (2026-12-23)

All milestones are merged. The dashboard is live at
<https://data.qcartier.dev>, image `0.1.0`.

| Success measure | Result |
|---|---|
| `make status` shows health, digest and Gold version | Healthy; image pinned by digest; Gold `aca445b4e8d3e61f` |
| Site from outside, `/metrics` blocked | `/` 200 from outside the home network; `/metrics` 403 from Cloudflare (404 from the app before the rule) |
| Gold update and rollback in one command, under a minute of downtime | `make deploy-data` and `make rollback-data` each switch the release, recreate the container and wait for its health check, well under a minute (healthy about 13 s after start); a broken release is switched back automatically |
| Under the memory limit with the blog and n8n | About 150 MB of the 768 MB limit |

The hostname and the WAF rule are described in the
[operations guide](../operations.md#public-deployment).
