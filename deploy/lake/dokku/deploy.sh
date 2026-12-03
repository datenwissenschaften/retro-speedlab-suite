#!/usr/bin/env bash
set -euo pipefail

if [[ $# -eq 0 ]]; then
    echo "Name the apps to deploy: retro-speedlab-lakehouse" >&2
    exit 1
fi
readonly APPS=("$@")
readonly HOST="${RUNNER_DOKKU:?set RUNNER_DOKKU, the ssh alias of the Home Lab dokku}"
readonly SERVER="${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of the Home Lab, the GPU server}"
readonly WHEELHOUSE="${WHEELHOUSE_DIR:?set WHEELHOUSE_DIR, the wheelhouse folder on the GPU server}"
readonly WHEELHOUSE_PORT=8765
SUITE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
readonly SUITE

on_server() {
    if [[ "$(hostname)" == "${SERVER}" ]]; then
        bash -c "$1"
    else
        ssh "${SERVER}" "$1"
    fi
}

if ! git -C "${SUITE}" diff --quiet HEAD; then
    echo "The suite has uncommitted changes: commit them, only HEAD ships" >&2
    exit 1
fi
bundle="$(mktemp -d)"
wheelhouse=""
cleanup() {
    rm -rf "${bundle}"
    [[ -z "${wheelhouse}" ]] || on_server "! kill -0 ${wheelhouse} 2>/dev/null || kill ${wheelhouse}"
}
trap cleanup EXIT
git -C "${SUITE}" archive HEAD | tar -x -C "${bundle}"
revisions="retro-speedlab-suite=$(git -C "${SUITE}" rev-parse HEAD)"
cp "${bundle}/deploy/lake/Dockerfile" "${bundle}/deploy/lake/Procfile" "${bundle}/deploy/lake/app.json" "${bundle}/"
git -C "${bundle}" init --quiet --initial-branch=main
git -C "${bundle}" add --all
git -C "${bundle}" -c user.name=deploy -c user.email=deploy@retrospeedlab.com commit --quiet \
    --message "${revisions}"
wheelhouse="$(on_server "cd ${WHEELHOUSE} && { python3 -m http.server ${WHEELHOUSE_PORT} --bind 127.0.0.1 >/dev/null 2>&1 & echo \$!; }")"
for app in "${APPS[@]}"; do
    git -C "${bundle}" push --force "${HOST}:${app}" main
done
