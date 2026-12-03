FROM ghcr.io/astral-sh/uv:0.13.0@sha256:cdc6093146eb3ff6a40107b38f008b789e050e77ad87865e381d9917da55a168 AS uv

FROM python:3.12-slim@sha256:a0f57064cbdcd6285fa45f51237ab0b35ea8ebaed06a1f5973e89e19dfb86704
ENV PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never UV_PROJECT_ENVIRONMENT=/app/.venv \
    PATH="/app/.venv/bin:${PATH}"
COPY --from=uv /uv /bin/
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --extra backend --no-install-project
COPY . .
RUN uv sync --frozen --no-dev --extra backend && date -u '+%Y.%-m.%-d' > .release-version
EXPOSE 5000
CMD exec uvicorn retrospeedlab.backend.main:app --host 0.0.0.0 --port "${PORT}" --no-access-log --proxy-headers \
    --forwarded-allow-ips "${TRUSTED_PROXY_IPS:?Set TRUSTED_PROXY_IPS to the reverse proxy address}"
