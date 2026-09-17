# Raspberry Pi K3s deployment

The Helm chart in `deploy/helm/france-dashboard` is the application deployment
unit. It assumes a 64-bit ARM node and a persistent volume containing the
published `data/gold` tree. The dashboard mounts that volume read-only; Airflow
or a separate refresh job owns bronze, silver, and gold writes.

Before installing K3s:

1. Confirm the Pi model, memory, 64-bit Linux image, SSD, hostname, static LAN
   address, and backup destination.
2. Enable memory cgroups and verify `kubectl get nodes` reports `arm64`.
3. Keep the K3s API, Airflow, Grafana, and Prometheus services on the private
   network. Expose only the dashboard ingress; `/metrics` is an internal
   service endpoint for Prometheus and is not part of the public ingress.
4. Build and publish an ARM64 image, then set `image.repository` and
   `image.tag` in a private values file. Do not use `latest` for a production
   release.
5. Create or restore the data persistent volume, then install with Helm:

```bash
helm upgrade --install france-dashboard deploy/helm/france-dashboard \
  --namespace france-dashboard --create-namespace \
  --set image.repository=ghcr.io/your-owner/france-data-vigilante \
  --set image.tag=<immutable-tag> \
  --set ingress.enabled=true \
  --set ingress.hosts[0].host=dashboard.example.test
```

This is a single-node deployment until additional Pi nodes and a tested
storage/backup design are available; it does not provide high availability.
