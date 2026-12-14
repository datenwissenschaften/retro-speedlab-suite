#!/usr/bin/env bash
set -euo pipefail

readonly HOST="${DATA_DOKKU:?set DATA_DOKKU, the ssh alias of the dokku on Kura}"
readonly SERVER="${DATA_SERVER:?set DATA_SERVER, the ssh alias of Kura, the data server}"
readonly APP=retro-speedlab-lakehouse
readonly LAKEHOUSE_USER=10002
readonly DATA="${FASTDATA_DIR:?set FASTDATA_DIR, the data disk of Kura}/lakehouse/data"
readonly NETWORK=retro-speedlab-lakehouse
readonly TRACES_NETWORK=retro-speedlab-traces
readonly RUNNER_SIGNALS="${RUNNER_SIGNALS_DIR:?set RUNNER_SIGNALS_DIR, the copy of the runner signal files on Kura}"

source "$(dirname "${BASH_SOURCE[0]}")/apps.sh"

dokku() {
    ssh "${HOST}" "$@"
}

ssh "${SERVER}" "mkdir -p ${DATA}/state ${DATA}/bronze ${DATA}/checkpoints ${DATA}/airflow && echo 0 > ${DATA}/state/relay-cursor \
    && sudo chown -R ${LAKEHOUSE_USER}:${LAKEHOUSE_USER} ${DATA}"
dokku apps:create "${APP}"
dokku storage:mount "${APP}" "${DATA}:/lake"
dokku storage:mount "${APP}" "${RUNNER_SIGNALS}:/runner:ro"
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
