#!/usr/bin/env bash
set -euo pipefail

readonly HOST="${RUNNER_DOKKU:?set RUNNER_DOKKU, the ssh alias of the dokku on the GPU server}"
readonly SERVER="${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of the GPU server}"
readonly BACKEND_HOST="${BACKEND_DOKKU:?set BACKEND_DOKKU, the ssh alias of the dokku of the backend}"
readonly WORKING="${RUNNER_WORKING_DIR:?set RUNNER_WORKING_DIR, the working folder of the runner on the GPU server}"
readonly APP=retro-speedlab-runner
readonly MAINTAINER_APP=retro-speedlab-maintainer
readonly BACKEND_APP=retro-speedlab-backend
readonly SUITE_REPOSITORY=datenwissenschaften/retro-speedlab-suite
readonly KAFKA_NETWORK=retro-speedlab-lakehouse
readonly TRACES_NETWORK=retro-speedlab-traces
readonly RUNNER_USER=10001

source "$(dirname "${BASH_SOURCE[0]}")/../dokku.sh"

dokku() {
    ssh "${HOST}" "$@"
}

copy_setting() {
    local host="$1" app="$2" name="$3" value
    value="$(ssh "${host}" config:get "${app}" "${name}")"
    [[ -n "${value}" ]] || { echo "${app} has no ${name}" >&2; exit 1; }
    dokku config:set --no-restart "${APP}" "${name}=${value}" >/dev/null
}

ensure_app "${HOST}" "${APP}"
ssh "${SERVER}" "sudo install -d -o ${RUNNER_USER} -g ${RUNNER_USER} ${WORKING}"
dokku storage:mount "${APP}" "${WORKING}:/speedlab/working"
dokku docker-options:add "${APP}" deploy,run "--gpus all --init --shm-size 2g"
dokku resource:limit --memory 6144m "${APP}"
dokku docker-options:add "${APP}" build "--network host"
dokku network:set "${APP}" attach-post-create "${KAFKA_NETWORK}" "${TRACES_NETWORK}"
dokku proxy:disable "${APP}"
dokku checks:disable "${APP}"
copy_setting "${BACKEND_HOST}" "${BACKEND_APP}" UPLOAD_API_KEY
copy_setting "${HOST}" "${MAINTAINER_APP}" CLAUDE_CODE_OAUTH_TOKEN

key="$(mktemp -u)"
ssh "${SERVER}" "ssh-keygen -q -t ed25519 -N '' -C ${APP}-lab -f ${key}"
ssh "${SERVER}" "cat ${key}.pub" | gh repo deploy-key add - --allow-write --title "${APP} lab" -R "${SUITE_REPOSITORY}"
private_key="$(ssh "${SERVER}" "base64 -w0 ${key} && rm -f ${key} ${key}.pub")"
dokku config:set --no-restart "${APP}" LAB_DEPLOY_KEY="${private_key}" >/dev/null
echo "Fill the wheelhouse once from WSL: bash deploy/wheelhouse.sh"
