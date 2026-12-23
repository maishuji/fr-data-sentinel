#!/usr/bin/env bash
# Start the production image with the same hardening as the Raspberry Pi
# service and check that it serves the dashboard (ADR 0009, PRD R7).
#
# Usage: scripts/smoke_test_image.sh [image] [gold-directory]
# Defaults: fr-data-sentinel:smoke, built beforehand, and the committed demo/gold.
set -euo pipefail

image="${1:-fr-data-sentinel:smoke}"
gold="$(cd "${2:-demo/gold}" && pwd)"
name="fr-data-sentinel-smoke-$$"
port="${SMOKE_PORT:-18050}"
base="http://127.0.0.1:${port}"

cleanup() {
  status=$?
  if [ "$status" -ne 0 ]; then
    echo "--- container logs ---"
    docker logs "$name" 2>&1 | tail -40 || true
  fi
  docker rm -f "$name" >/dev/null 2>&1 || true
  exit "$status"
}
trap cleanup EXIT

docker run -d --name "$name" \
  --read-only --tmpfs /tmp:size=64m \
  --cap-drop ALL --security-opt no-new-privileges:true \
  --memory 768m \
  -e FRANCE_DASHBOARD_METRICS=off \
  -v "$gold:/app/data/gold:ro" \
  -p "127.0.0.1:${port}:8050" \
  "$image" >/dev/null

echo "Waiting for the health check..."
for _ in $(seq 1 60); do
  health="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}no-healthcheck{{end}}' "$name")"
  [ "$health" = no-healthcheck ] && { echo "The image has no HEALTHCHECK"; exit 1; }
  [ "$health" = healthy ] && break
  if [ "$(docker inspect -f '{{.State.Running}}' "$name")" != true ]; then
    echo "Container stopped"; exit 1
  fi
  sleep 2
done
[ "$health" = healthy ] || { echo "Container not healthy: $health"; exit 1; }

check() { # path, expected status, optional text the body must contain
  local body code
  body="$(mktemp)"
  code="$(curl -sS --max-time 10 -o "$body" -w '%{http_code}' "$base$1" || true)"
  if [ "$code" != "$2" ] || { [ -n "${3:-}" ] && ! grep -q "$3" "$body"; }; then
    echo "FAIL $1: HTTP $code (expected $2${3:+ with \"$3\"})"; rm -f "$body"; exit 1
  fi
  echo "ok   $1 -> $code"
  rm -f "$body"
}

check /healthz 200 '"status"'
check / 200 '<html lang="fr">'
# Dash links the stylesheets and scripts from assets/ only if the folder exists.
check / 200 '/assets/dashboard.css'
repo="$(cd "$(dirname "$0")/.." && pwd)"
for asset in "$repo"/assets/*; do
  check "/assets/$(basename "$asset")" 200
done
check /economie 200 '<html lang="fr">'
check /_dash-layout 200 '"props"'
check /metrics 404

server="$(docker exec "$name" sh -c 'cat /proc/1/cmdline | tr "\0" " "')"
case "$server" in
  *gunicorn*) echo "ok   PID 1 is gunicorn" ;;
  *) echo "FAIL PID 1 is not gunicorn: $server"; exit 1 ;;
esac
[ "$(docker exec "$name" id -u)" != 0 ] || { echo "FAIL running as root"; exit 1; }
echo "ok   runs as uid $(docker exec "$name" id -u)"
if docker exec "$name" sh -c 'touch /app/probe' 2>/dev/null; then
  echo "FAIL root filesystem is writable"; exit 1
fi
echo "ok   root filesystem is read-only"

if docker logs "$name" 2>&1 | grep -E '\[ERROR\]|Traceback'; then
  echo "FAIL errors in the container logs"; exit 1
fi
echo "ok   no errors in the logs"

docker stats --no-stream --format 'memory {{.MemUsage}}' "$name"
echo "Smoke test passed"
