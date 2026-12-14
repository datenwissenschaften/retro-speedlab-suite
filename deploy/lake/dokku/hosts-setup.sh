#!/usr/bin/env bash
set -euo pipefail

readonly APP=retro-speedlab-hosts
readonly BACKEND_URL=https://api.retrospeedlab.com
readonly STORAGE=/var/lib/dokku/data/storage
readonly KURA_DATA="${FASTDATA_DIR:?set FASTDATA_DIR, the data disk of Kura}/retro-speedlab-hosts"
readonly KURA="${DATA_SERVER:?set DATA_SERVER, the ssh alias of Kura, the data server}"
readonly KURA_DOKKU="${DATA_DOKKU:?set DATA_DOKKU, the ssh alias of the dokku on Kura}"

setup() {
    local host="$1" name="$2"
    ssh "${host}" apps:create "${APP}"
    ssh "${host}" storage:ensure-directory "${APP}"
    ssh "${host}" storage:mount "${APP}" "${STORAGE}/${APP}:/disks/root:ro"
    ssh "${host}" docker-options:add "${APP}" deploy "--init"
    ssh "${host}" ps:set "${APP}" restart-policy unless-stopped
    ssh "${host}" resource:limit --memory 96m --cpu 0.1 "${APP}"
    ssh "${host}" proxy:disable "${APP}"
    ssh "${host}" checks:disable "${APP}"
    ssh "${host}" config:set --no-restart "${APP}" HOST_NAME="${name}" BACKEND_URL="${BACKEND_URL}" GPU=none >/dev/null
}

setup dokku mado
setup "${KURA_DOKKU}" kura
ssh "${KURA}" "sudo mkdir -p ${KURA_DATA}"
ssh "${KURA_DOKKU}" storage:mount "${APP}" "${KURA_DATA}:/disks/data:ro"
echo "Deploy the collectors after the lakehouse knows hosts.metrics: bash deploy/lake/dokku/hosts-deploy.sh"
