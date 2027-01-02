FROM node:22.23.5-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb AS node

FROM golang:1.27-alpine@sha256:8a75a689dd0c842764e6df05ff6d8a06fd2c2824f3668352f747bef28e6b39fa AS gitleaks
ARG GITLEAKS=8.30.1
ADD --checksum=sha256:e90fb266d75837e75894c778bf594ab8e2787f12dce5a62651f21b893eaf9abb \
    https://github.com/gitleaks/gitleaks/archive/refs/tags/v${GITLEAKS}.tar.gz /tmp/gitleaks.tar.gz
WORKDIR /src
RUN tar -xzf /tmp/gitleaks.tar.gz --strip-components=1 \
    && go get golang.org/x/crypto@v0.62.0 golang.org/x/text@v0.45.0 github.com/klauspost/compress@v1.21.0 \
    && CGO_ENABLED=0 go build -trimpath -o /gitleaks \
        -ldflags "-s -w -X github.com/zricethezav/gitleaks/v8/version.Version=${GITLEAKS}" .

# Wolfi: glibc, so torch runs where Alpine's musl would not, and patched continuously, unlike Debian slim's open CVEs
FROM cgr.dev/chainguard/wolfi-base@sha256:b21adfae7b9dbb0d111b082ad484b38ec007d86b3bdc5b67b2bdeafbeebb82d1
ENV LANG=C.UTF-8 PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never UV_HTTP_TIMEOUT=300 \
    UV_PROJECT_ENVIRONMENT=/opt/venv VIRTUAL_ENV=/opt/venv PATH="/opt/venv/bin:${PATH}"
# Wolfi's base has only busybox, so the agents' shell gets its GNU tools explicitly
RUN apk add --no-cache python-3.12 ffmpeg mesa-gl glib libstdc++ git sudo shadow \
        bash coreutils grep sed findutils gnutar gzip diffutils procps
COPY --from=ghcr.io/astral-sh/uv:0.13.0 /uv /bin/
COPY --from=gitleaks /gitleaks /usr/local/bin/
COPY --from=node /usr/local/bin/node /usr/local/bin/node
ARG WHEELHOUSE
ARG CLAUDE_CODE=claude-code-linux-x64-2.1.316.tgz
ARG CLAUDE_CODE_SHA256=745e1b196eb475161a185a00f5e1144d7324ec6094e21149eae719fa42481000
RUN python -c "import sys, urllib.request; urllib.request.urlretrieve(sys.argv[1], '/tmp/claude.tgz')" \
        "${WHEELHOUSE}/${CLAUDE_CODE}" \
    && echo "${CLAUDE_CODE_SHA256}  /tmp/claude.tgz" | sha256sum --check \
    && tar -xzf /tmp/claude.tgz -C /tmp package/claude \
    && install /tmp/package/claude /usr/local/bin/claude \
    && rm -rf /tmp/claude.tgz /tmp/package
WORKDIR /speedlab
COPY pyproject.toml uv.lock ./
RUN uv export --frozen --no-dev --extra runner --no-emit-project --quiet --output-file /tmp/requirements.txt \
    && uv venv /opt/venv \
    && uv pip install --no-deps --no-index --find-links "${WHEELHOUSE}/" --requirement /tmp/requirements.txt
COPY . /speedlab/
RUN uv pip install --no-deps --editable . \
    && groupadd --gid 10001 runner \
    && useradd --uid 10001 --gid runner --create-home --shell /bin/bash runner \
    && useradd --uid 10002 --gid runner --create-home --shell /bin/bash agent \
    && install --mode=0440 deploy/runner/sandbox/sudoers /etc/sudoers.d/runner \
    && visudo --check --file=/etc/sudoers.d/runner
USER runner
CMD ["python", "-m", "retrospeedlab.runner", "rotate", "src/retrospeedlab/runner/config.yaml"]
