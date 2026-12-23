# ADR 0012: Public access through a Cloudflare Tunnel

- **Status:** Accepted (owner decision, 2026-12-22)
- **Date:** 2026-12-22

## Context
The dashboard is a portfolio project: recruiters must be able to open it with
HTTPS and no account. The Pi sits on a home connection, behind a router that
forwards no port and refuses connections from the internet (checked on
2026-12-22). The owner's domain `qcartier.dev` now uses Cloudflare DNS, and
the Pi already runs a Cloudflare Tunnel connector, `cloudflared`, defined in
`raspberry-utils` (its ADR 0004). The app serves `/metrics` (Prometheus) on
the same port as the pages.

## Decision
- The dashboard is published at `https://data.qcartier.dev` through the
  existing tunnel. Cloudflare terminates HTTPS. The tunnel only opens outbound
  connections, so no router port is opened and the home IP is not published.
- The container joins the external Docker network `tunnel`, and the public
  hostname points to `http://fr-data-sentinel:8050`, so D4 names the
  container `fr-data-sentinel`. Port 8050 is also bound to `127.0.0.1` on the
  Pi for access through an SSH tunnel, never to the LAN.
- `/metrics` is not public. Nothing scrapes it on the Pi, so production turns
  the endpoint off with an environment setting (D2). A Cloudflare WAF custom
  rule also blocks the path, as a second layer.
- The public hostname is added only after the D4 deployment passes its
  checks through the SSH tunnel.

## Consequences
- Anyone can open the dashboard. It holds only public statistics and no
  accounts, so no access control is needed.
- Cloudflare sees the traffic and becomes a dependency. If the tunnel is
  down, the site is unreachable, but the Pi and its other services are not
  affected.
- Cloudflare's free cache and DDoS protection sit in front of a 4 GB Pi.
- The hostname and WAF rule live in the Cloudflare dashboard. The
  `raspberry-utils` Cloudflare Tunnel guide records them.

## Implementation notes (D5, 2026-12-23)
- The route is a "published application" on the tunnel (the current
  dashboard's name for a public hostname); the WAF rule is the custom rule
  `Block metrics` (URI Path equals `/metrics`, Block) under the domain's
  **Security rules**. Steps and the reasoning are in the
  [operations guide](../operations.md#public-deployment).
- Checked from outside: `/` 200, `/metrics` 403. The rule matches the exact
  path; `/metrics/` and `/METRICS` return the normal page, not metrics.

## Alternatives considered
- **Tailscale Funnel:** no domain needed, but only a `*.ts.net` address and
  less control over caching and rules.
- **Port forwarding to a reverse proxy:** opens the home network, publishes
  the home IP, needs certificate renewal, and mobile operators often
  block inbound traffic.
- **Private only (SSH tunnel or LAN):** safest, but recruiters could not open
  it.
