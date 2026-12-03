#!/usr/bin/env bash
set -euo pipefail

readonly HOST="${RUNNER_DOKKU:?set RUNNER_DOKKU, the ssh alias of the Home Lab dokku}"
readonly SERVER="${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of the Home Lab, the GPU server}"
readonly APP=retro-speedlab-lakehouse
readonly LAKEHOUSE_USER=10002
readonly DATA="${FASTDATA_DIR:?set FASTDATA_DIR, the data disk of the Home Lab}/lakehouse/data"
readonly NETWORK=retro-speedlab-lakehouse
readonly TRACES_NETWORK=retro-speedlab-traces
readonly RUNNER_WORKING="${RUNNER_WORKING_DIR:?set RUNNER_WORKING_DIR, the working folder of the runner on the GPU server}"

source "$(dirname "${BASH_SOURCE[0]}")/apps.sh"

dokku() {
    ssh "${HOST}" "$@"
}

ssh "${SERVER}" "mkdir -p ${DATA}/state ${DATA}/bronze ${DATA}/checkpoints ${DATA}/airflow && echo 0 > ${DATA}/state/relay-cursor \
    && sudo chown -R ${LAKEHOUSE_USER}:${LAKEHOUSE_USER} ${DATA}"
dokku apps:create "${APP}"
dokku storage:mount "${APP}" "${DATA}:/lake"
dokku storage:mount "${APP}" "${RUNNER_WORKING}:/runner:ro"
dokku docker-options:add "${APP}" build "--network host"
dokku docker-options:add "${APP}" deploy "--cpu-shares 2048 --init"
dokku ps:set "${APP}" restart-policy unless-stopped
dokku network:set "${APP}" attach-post-deploy "${NETWORK}" "${TRACES_NETWORK}"
dokku resource:limit --process-type stream --memory 2560m --cpu 4 "${APP}"
dokku resource:limit --process-type relay --memory 256m --cpu 0.25 "${APP}"
dokku resource:limit --process-type chat --memory 256m --cpu 0.1 "${APP}"
dokku resource:limit --process-type airflow --memory 3584m --cpu 2 "${APP}"
dokku proxy:disable "${APP}"
dokku checks:disable "${APP}"
echo "Fill the wheelhouse once from WSL: bash deploy/wheelhouse.sh; the lake keys come from deploy/lake/dokku/lake-keys.sh"
require_secret "${HOST}" "${APP}" AIRFLOW__API_AUTH__JWT_SECRET "the output of openssl rand -hex 32"
