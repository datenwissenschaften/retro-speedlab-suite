FROM node:22.23.5-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb AS node

FROM ghcr.io/astral-sh/uv:0.13.0@sha256:cdc6093146eb3ff6a40107b38f008b789e050e77ad87865e381d9917da55a168 AS uv

FROM golang:1.27-alpine@sha256:8a75a689dd0c842764e6df05ff6d8a06fd2c2824f3668352f747bef28e6b39fa AS gitleaks
ARG GITLEAKS=8.30.1
ADD --checksum=sha256:e90fb266d75837e75894c778bf594ab8e2787f12dce5a62651f21b893eaf9abb \
    https://github.com/gitleaks/gitleaks/archive/refs/tags/v${GITLEAKS}.tar.gz /tmp/gitleaks.tar.gz
WORKDIR /src
RUN tar -xzf /tmp/gitleaks.tar.gz --strip-components=1 \
    && go get golang.org/x/crypto@v0.62.0 golang.org/x/text@v0.45.0 github.com/klauspost/compress@v1.21.0 \
    && CGO_ENABLED=0 go build -trimpath -o /gitleaks \
        -ldflags "-s -w -X github.com/zricethezav/gitleaks/v8/version.Version=${GITLEAKS}" .

FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
ENV PYTHONUNBUFFERED=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
RUN apt-get update \
    && apt-get install --yes --no-install-recommends git ca-certificates curl ffmpeg jq libgl1 libglib2.0-0 openssh-client procps rsync sudo unzip \
        openjdk-21-jre-headless \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10001 --create-home maintainer \
    && useradd --uid 10002 --create-home agent
COPY --from=uv /uv /uvx /bin/
COPY --from=gitleaks /gitleaks /usr/local/bin/
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
    && npm install --global --no-fund --no-audit @openai/codex@0.172.0
ARG PYPI_PROXY=http://127.0.0.1:18092/index/ UV_HTTP_TIMEOUT=900
WORKDIR /app
COPY pyproject.toml uv.lock ./
# the agent sandbox ships in repo-steward's repository, not its wheel, so it comes from the tag of the locked version
RUN --mount=type=cache,target=/root/.cache/uv \
    uv export --frozen --no-dev --extra maintainer --no-emit-project --quiet --output-file /tmp/requirements.txt \
    && steward="$(sed -n 's/^repo-steward==\([^ ]*\).*/\1/p' /tmp/requirements.txt)" \
    && test -n "${steward}" \
    && git clone --quiet --depth 1 --branch "v${steward}" https://github.com/datenwissenschaften/repo-steward /tmp/steward \
    && uv venv /app/.venv \
    && uv pip install --python /app/.venv --index-url "${PYPI_PROXY}" --no-deps --require-hashes \
        --requirement /tmp/requirements.txt \
    && install --mode=0440 /tmp/steward/deploy/sandbox/sudoers /etc/sudoers.d/steward \
    && visudo --check --file=/etc/sudoers.d/steward \
    && install --mode=0755 /tmp/steward/deploy/sandbox/claude-as-agent /usr/local/bin/ \
    && rm -rf /tmp/steward /tmp/requirements.txt
COPY . .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv pip install --python /app/.venv --index-url "${PYPI_PROXY}" --no-deps --editable .
ENV UV_CACHE_DIR=/workspace/agent/cache/uv UV_LOCK_TIMEOUT=3000 npm_config_cache=/workspace/agent/cache/npm PATH="/app/.venv/bin:${PATH}" \
    CODEX_HOME=/workspace/codex REPO_STEWARD_CONFIG=/app/deploy/maintainer/steward.yaml
USER maintainer
CMD ["repo-steward", "run"]
