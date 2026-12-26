#!/usr/bin/env bash
set -euo pipefail

readonly HOST="${RUNNER_DOKKU:?set RUNNER_DOKKU, the ssh alias of the dokku on Kamado, the GPU server}"
readonly DATA="${DATA_SERVER:?set DATA_SERVER, the ssh alias of Kura, the data server}"
readonly WHEELHOUSE="${WHEELHOUSE_DIR:?set WHEELHOUSE_DIR, the wheelhouse folder on Kura}"
readonly APP=retro-speedlab-runner
readonly WHEELHOUSE_PORT=8765
SUITE="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
readonly SUITE

source "${SUITE}/deploy/dokku.sh"

on_data() {
    if [[ "$(hostname)" == "${DATA}" ]]; then
        bash -c "$*"
    else
        ssh "${DATA}" "$*"
    fi
}

bundle="$(mktemp -d)"
wheelhouse=""
cleanup() {
    rm -rf "${bundle}"
    [[ -z "${wheelhouse}" ]] || on_data "! kill -0 ${wheelhouse} 2>/dev/null || kill ${wheelhouse}"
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
# Kamado has no shell for Kura: its build fetches the wheelhouse from Kura over WireGuard, as the runner sends events and traces
kura="$(kura_wireguard on_data)"
wheelhouse="$(on_data "cd ${WHEELHOUSE} && { python3 -m http.server ${WHEELHOUSE_PORT} --bind ${kura} >/dev/null 2>&1 & echo \$!; }")"
ssh "${HOST}" docker-options:clear "${APP}" build
ssh "${HOST}" docker-options:add "${APP}" build "--network host --build-arg WHEELHOUSE=http://${kura}:${WHEELHOUSE_PORT}"
ssh "${HOST}" config:set --no-restart "${APP}" SOURCE_REVISIONS="${revisions}" KAFKA_BOOTSTRAP="${kura}:${WIREGUARD_KAFKA_PORT}" \
    TEMPO_OTLP="http://${kura}:${WIREGUARD_OTLP_PORT}" >/dev/null
git -C "${bundle}" push --force "${HOST}:${APP}" main
