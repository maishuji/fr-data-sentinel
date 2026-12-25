FROM ghcr.io/astral-sh/uv:0.9.21-python3.11-bookworm-slim

LABEL org.opencontainers.image.source="https://github.com/maishuji/fr-data-sentinel" \
      org.opencontainers.image.description="French public statistics dashboard (Dash) served by gunicorn" \
      org.opencontainers.image.licenses="MIT"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

RUN groupadd --system app && useradd --system --gid app app

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY --chown=app:app app.py gunicorn.conf.py ./
COPY --chown=app:app src ./src
COPY --chown=app:app assets ./assets
COPY --chown=app:app scripts ./scripts

# Gold is mounted here at runtime, read-only (ADR 0010); the image holds no data.
RUN install -d -o app -g app /app/data/gold

USER app

EXPOSE 8050

HEALTHCHECK --interval=30s --timeout=3s --start-period=30s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8050/healthz', timeout=2)"]

# Production server (ADR 0009). `make run` keeps Flask's development server.
CMD ["gunicorn", "--config", "gunicorn.conf.py", "app:server"]
