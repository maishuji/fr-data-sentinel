"""gunicorn settings for the production container (ADR 0009).

Start with: gunicorn --config gunicorn.conf.py app:server
Every value can be overridden with the environment variable named beside it.
"""
import os

bind = f"0.0.0.0:{os.environ.get('DASH_PORT', '8050')}"

# Two processes, so one slow or crashed worker does not block every visitor,
# with threads for the many small Dash callback requests of one page.
workers = int(os.environ.get("GUNICORN_WORKERS", "2"))
worker_class = "gthread"
threads = int(os.environ.get("GUNICORN_THREADS", "4"))

# Load the Gold tables once, before forking: workers share those memory pages.
preload_app = True

# The longest callbacks (international comparisons) take well under a second.
timeout = int(os.environ.get("GUNICORN_TIMEOUT", "60"))
graceful_timeout = 20
keepalive = 5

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

# gunicorn 27 opens a control socket under the home directory, which is
# read-only here. Nothing uses it: workers are managed by restarting the
# container.
control_socket_disable = True
