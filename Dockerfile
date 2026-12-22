# syntax=docker/dockerfile:1

# ---- build: install the package and its runtime deps into /app/.venv ----
FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Dependencies first so they stay cached when only the source changes.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

# .git is not in the build context, so setuptools-scm needs the version from outside.
ARG VERSION=0.0.0
COPY README.md LICENSE ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    SETUPTOOLS_SCM_PRETEND_VERSION=${VERSION} uv sync --frozen --no-dev --no-editable

# ---- runtime ----
FROM python:3.12-slim

RUN useradd --create-home --uid 1000 fintables \
    && mkdir /data && chown fintables:fintables /data

COPY --from=builder --chown=fintables:fintables /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    # Session tokens (session.json) and an optional .env live here; mount a volume to keep them.
    FINTABLES_CONFIG_DIR=/data \
    # FastMCP binds to 127.0.0.1 by default, which is unreachable from outside the container.
    FASTMCP_HOST=0.0.0.0 \
    FASTMCP_PORT=8000

USER fintables
WORKDIR /data
VOLUME ["/data"]
EXPOSE 8000

ENTRYPOINT ["fintables"]
CMD ["mcp", "--transport", "http"]
