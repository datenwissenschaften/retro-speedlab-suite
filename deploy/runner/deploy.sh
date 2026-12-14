#!/usr/bin/env bash
set -euo pipefail

readonly HOST="${RUNNER_DOKKU:?set RUNNER_DOKKU, the ssh alias of the dokku on Kamado, the GPU server}"
readonly SERVER="${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of Kamado, the GPU server}"
readonly WHEELHOUSE="${WHEELHOUSE_DIR:?set WHEELHOUSE_DIR, the wheelhouse folder on Kura and Kamado}"
readonly APP=retro-speedlab-runner
readonly WHEELHOUSE_PORT=8765
SUITE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
readonly SUITE

on_server() {
    if [[ "$(hostname)" == "${SERVER}" ]]; then
        bash -c "$1"
    else
        ssh "${SERVER}" "$1"
    fi
}

bundle="$(mktemp -d)"
wheelhouse=""
cleanup() {
    rm -rf "${bundle}"
    [[ -z "${wheelhouse}" ]] || on_server "! kill -0 ${wheelhouse} 2>/dev/null || kill ${wheelhouse}"
}
trap cleanup EXIT

if ! git -C "${SUITE}" diff --quiet HEAD; then
    echo "The suite has uncommitted changes: commit them, only HEAD ships" >&2
    exit 1
fi
git -C "${SUITE}" archive HEAD | tar -x -C "${bundle}"
revisions="retro-speedlab-suite=$(git -C "${SUITE}" rev-parse HEAD)"
cp "${bundle}/deploy/runner/Dockerfile" "${bundle}/deploy/runner/app.json" "${bundle}/"

git -C "${bundle}" init --quiet --initial-branch=main
git -C "${bundle}" add --all
git -C "${bundle}" -c user.name=deploy -c user.email=deploy@retrospeedlab.com commit --quiet --message "${revisions}"
wheelhouse="$(on_server "cd ${WHEELHOUSE} && { python3 -m http.server ${WHEELHOUSE_PORT} --bind 127.0.0.1 >/dev/null 2>&1 & echo \$!; }")"
ssh "${HOST}" config:set --no-restart "${APP}" SOURCE_REVISIONS="${revisions}" >/dev/null
git -C "${bundle}" push --force "${HOST}:${APP}" main
