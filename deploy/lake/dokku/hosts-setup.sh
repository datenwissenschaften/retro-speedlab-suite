#!/usr/bin/env bash
set -euo pipefail

readonly APP=retro-speedlab-hosts
readonly BACKEND_URL=https://api.retrospeedlab.com
readonly STORAGE=/var/lib/dokku/data/storage
readonly HOME_LAB_DATA="${FASTDATA_DIR:?set FASTDATA_DIR, the data disk of the Home Lab}/retro-speedlab-hosts"
readonly HOME_LAB="${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of the Home Lab, the GPU server}"
readonly HOME_LAB_DOKKU="${RUNNER_DOKKU:?set RUNNER_DOKKU, the ssh alias of the Home Lab dokku}"

setup() {
    local host="$1" name="$2" gpu="$3"
    ssh "${host}" apps:create "${APP}"
    ssh "${host}" storage:ensure-directory "${APP}"
    ssh "${host}" storage:mount "${APP}" "${STORAGE}/${APP}:/disks/root:ro"
    ssh "${host}" docker-options:add "${APP}" deploy "--init"
    ssh "${host}" ps:set "${APP}" restart-policy unless-stopped
    ssh "${host}" resource:limit --memory 96m --cpu 0.1 "${APP}"
    ssh "${host}" proxy:disable "${APP}"
    ssh "${host}" checks:disable "${APP}"
    ssh "${host}" config:set --no-restart "${APP}" HOST_NAME="${name}" BACKEND_URL="${BACKEND_URL}" GPU="${gpu}" >/dev/null
}

setup dokku main none
setup "${HOME_LAB_DOKKU}" home-lab nvidia
ssh "${HOME_LAB_DOKKU}" docker-options:add "${APP}" deploy "--gpus all"
ssh "${HOME_LAB_DOKKU}" config:set --no-restart "${APP}" NVIDIA_DRIVER_CAPABILITIES=utility >/dev/null
ssh "${HOME_LAB}" "sudo mkdir -p ${HOME_LAB_DATA}"
ssh "${HOME_LAB_DOKKU}" storage:mount "${APP}" "${HOME_LAB_DATA}:/disks/data:ro"
echo "Deploy the collectors after the lakehouse knows hosts.metrics: bash deploy/lake/dokku/hosts-deploy.sh"
