FROM ghcr.io/astral-sh/uv:0.9.21-python3.11-bookworm-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

RUN groupadd --system app && useradd --system --gid app app

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY --chown=app:app app.py ./
COPY --chown=app:app src ./src
COPY --chown=app:app scripts ./scripts

RUN install -d -o app -g app /app/data/gold

USER app

EXPOSE 8050

CMD ["python", "app.py"]
