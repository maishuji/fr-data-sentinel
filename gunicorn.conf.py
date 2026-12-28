"""gunicorn settings for the production container (ADR 0009).

Start with: gunicorn --config gunicorn.conf.py app:server
Every value can be overridden with the environment variable named beside it.
"""
import os

# gunicorn reads these lower-case module names as its settings.
# pylint: disable=invalid-name

bind = f"{os.environ.get('DASH_HOST', '0.0.0.0')}:{os.environ.get('DASH_PORT', '8050')}"

# Two processes, so one slow or crashed worker does not block every visitor,
# with threads for the many small Dash callback requests of one page.
# Prometheus counters are per process: where /metrics is scraped, set
# GUNICORN_WORKERS=1 (the Helm chart does).
workers = int(os.environ.get("GUNICORN_WORKERS", "2"))
worker_class = "gthread"
threads = int(os.environ.get("GUNICORN_THREADS", "4"))

# Load the Gold tables once, before forking: workers share those memory pages.
preload_app = True

# The longest callbacks (international comparisons) take well under a second.
timeout = int(os.environ.get("GUNICORN_TIMEOUT", "60"))
graceful_timeout = 20

# Must stay above the 90 seconds for which the Cloudflare Tunnel keeps an idle
# connection to reuse it. If the server closes first, a request sent at that
# moment is lost and the visitor gets an error 502.
keepalive = 120

# Recycle workers now and then so a slow leak cannot grow without bound.
max_requests = 2000
max_requests_jitter = 200

# The root filesystem is read-only: heartbeat files go to the /tmp tmpfs.
worker_tmp_dir = "/tmp"

# Logs on stdout and stderr for `docker logs`. Behind the Cloudflare Tunnel,
# the client address is the tunnel container, so no visitor IP is logged.
accesslog = "-"
errorlog = "-"
access_log_format = '%(t)s "%(r)s" %(s)s %(b)s %(M)sms'

# gunicorn 27 opens a control socket by default; the system user has no home
# directory and the root filesystem is read-only, so it would only log a
# warning. Nothing uses it: workers are managed by restarting the container.
control_socket_disable = True


def post_worker_init(worker):
    """Load the home page once, before this worker serves visitors.

    Dash registers its scripts during a worker's first request. A browser asks
    for them all at once, so on a new worker some were refused with an error
    500 and the visitor saw a blank page.
    """
    worker.app.wsgi().test_client().get("/")
