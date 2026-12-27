FROM node:22.23.5-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb AS node

FROM python:3.12-slim@sha256:a0f57064cbdcd6285fa45f51237ab0b35ea8ebaed06a1f5973e89e19dfb86704
ENV PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never UV_HTTP_TIMEOUT=300 \
    UV_PROJECT_ENVIRONMENT=/opt/venv VIRTUAL_ENV=/opt/venv PATH="/opt/venv/bin:${PATH}"
RUN apt-get update \
    && apt-get install --yes --no-install-recommends ffmpeg libgl1 libglib2.0-0 git sudo \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.13.0 /uv /bin/
COPY --from=ghcr.io/gitleaks/gitleaks:v8.30.1 /usr/bin/gitleaks /usr/local/bin/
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
    && useradd --uid 10001 --create-home runner \
    && useradd --uid 10002 --gid runner --create-home agent \
    && install --mode=0440 deploy/runner/sandbox/sudoers /etc/sudoers.d/runner \
    && visudo --check --file=/etc/sudoers.d/runner
USER runner
CMD ["python", "-m", "retrospeedlab.runner", "rotate", "src/retrospeedlab/runner/config.yaml"]
