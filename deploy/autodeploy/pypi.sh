#!/usr/bin/env bash
set -euo pipefail

readonly SERVER="${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of the Home Lab, the GPU server}"
readonly DOKKU_HOST="${RUNNER_DOKKU:?set RUNNER_DOKKU, the ssh alias of the Home Lab dokku}"
readonly APP=retro-speedlab-pypi
readonly IMAGE=epicwink/proxpi:1.3.1@sha256:c1c21a5dba50385918116bea30a96fd7227193deef85fdde2d015897dcf4eb5c
readonly CACHE="${FASTDATA_DIR:?set FASTDATA_DIR, the data disk of the Home Lab}/pypi"
readonly PORT=18092
readonly CACHE_BYTES=100000000000
readonly DOWNLOAD_SECONDS=900
readonly MEMORY=512m

dokku() {
    ssh "${DOKKU_HOST}" "$@"
}

ssh "${SERVER}" sudo install --directory "${CACHE}"
dokku apps:exists "${APP}" >/dev/null 2>&1 || dokku apps:create "${APP}"
dokku ps:set "${APP}" restart-policy unless-stopped
dokku docker-options:clear "${APP}" deploy
dokku docker-options:add "${APP}" deploy "--publish 127.0.0.1:${PORT}:5000"
dokku resource:limit --memory "${MEMORY}" "${APP}"
dokku proxy:disable "${APP}"
dokku checks:disable "${APP}"
[[ "$(dokku storage:list "${APP}")" == *"${CACHE}:/cache"* ]] || dokku storage:mount "${APP}" "${CACHE}:/cache"
dokku config:set --no-restart "${APP}" PROXPI_CACHE_DIR=/cache PROXPI_CACHE_SIZE="${CACHE_BYTES}" \
    PROXPI_DOWNLOAD_TIMEOUT="${DOWNLOAD_SECONDS}"
dokku git:from-image "${APP}" "${IMAGE}" || dokku ps:rebuild "${APP}"
echo "PyPI proxy: http://127.0.0.1:${PORT}/index/ on ${SERVER}, for builds with --network host"
