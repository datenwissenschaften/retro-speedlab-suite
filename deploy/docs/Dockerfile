FROM ghcr.io/astral-sh/uv:0.13.0@sha256:cdc6093146eb3ff6a40107b38f008b789e050e77ad87865e381d9917da55a168 AS uv

FROM python:3.12-slim@sha256:a0f57064cbdcd6285fa45f51237ab0b35ea8ebaed06a1f5973e89e19dfb86704 AS build
ENV PYTHONUNBUFFERED=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY --from=uv /uv /bin/
WORKDIR /suite
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --extra docs --no-install-project
COPY src src
COPY docs-site docs-site
ARG NUMBERS_HOUR
RUN uv run --frozen --no-dev --extra docs zensical build --config-file docs-site/mkdocs.yml --clean --strict

FROM nginx:1.27.5-alpine
COPY deploy/docs/docs.conf /etc/nginx/conf.d/default.conf
COPY --from=build /suite/docs-site/site /usr/share/nginx/html
