FROM node:22.23.5-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb AS node

FROM ghcr.io/astral-sh/uv:0.13.0@sha256:cdc6093146eb3ff6a40107b38f008b789e050e77ad87865e381d9917da55a168 AS uv

FROM python:3.12-slim@sha256:a0f57064cbdcd6285fa45f51237ab0b35ea8ebaed06a1f5973e89e19dfb86704
ENV PYTHONUNBUFFERED=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
RUN apt-get update \
    && apt-get install --yes --no-install-recommends git ca-certificates curl ffmpeg libgl1 libglib2.0-0 openssh-client procps unzip \
        openjdk-21-jre-headless \
    && rm -rf /var/lib/apt/lists/* \
    && git config --system --add safe.directory /workspace/mirrors/retro-speedlab-suite.git
RUN apt-get update \
    && apt-get install --yes --no-install-recommends sudo \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10001 --create-home maintainer \
    && useradd --uid 10002 --create-home agent
COPY --from=uv /uv /uvx /bin/
COPY --from=ghcr.io/gitleaks/gitleaks:v8.30.1 /usr/bin/gitleaks /usr/local/bin/
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
    && npm install --global --no-fund --no-audit @openai/codex@0.172.0
ARG PYPI_PROXY=http://127.0.0.1:18092/index/ UV_HTTP_TIMEOUT=900
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv export --frozen --no-dev --extra maintainer --no-emit-project --quiet --output-file /tmp/requirements.txt \
    && uv venv /app/.venv \
    && uv pip install --python /app/.venv --index-url "${PYPI_PROXY}" --no-deps --require-hashes \
        --requirement /tmp/requirements.txt
COPY . .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --python /app/.venv --index-url "${PYPI_PROXY}" --no-deps --editable . \
    && install --mode=0440 deploy/maintainer/sandbox/sudoers /etc/sudoers.d/maintainer \
    && visudo --check --file=/etc/sudoers.d/maintainer \
    && install --mode=0755 deploy/maintainer/sandbox/claude-as-agent deploy/maintainer/sandbox/codex-as-agent /usr/local/bin/
ENV UV_CACHE_DIR=/workspace/agent/cache/uv UV_LOCK_TIMEOUT=3000 npm_config_cache=/workspace/agent/cache/npm PATH="/app/.venv/bin:${PATH}" \
    CODEX_HOME=/workspace/codex
USER maintainer
CMD ["python", "-m", "retrospeedlab.maintainer", "run"]
