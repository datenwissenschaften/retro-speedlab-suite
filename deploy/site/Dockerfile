FROM ghcr.io/astral-sh/uv:0.13.0@sha256:cdc6093146eb3ff6a40107b38f008b789e050e77ad87865e381d9917da55a168 AS uv

FROM python:3.12-slim@sha256:a0f57064cbdcd6285fa45f51237ab0b35ea8ebaed06a1f5973e89e19dfb86704 AS build
ENV PYTHONUNBUFFERED=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY --from=uv /uv /bin/
WORKDIR /suite
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN uv run --frozen --no-dev python -m retrospeedlab.arcade.site build /html

FROM nginx:1.27.5-alpine
COPY deploy/site/site.conf /etc/nginx/conf.d/default.conf
COPY --from=build /html /usr/share/nginx/html
