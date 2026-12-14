#!/usr/bin/env bash
set -euo pipefail

readonly HOST="${RUNNER_DOKKU:?set RUNNER_DOKKU, the ssh alias of the dokku on Kamado, the GPU server}"
readonly SERVER="${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of Kamado, the GPU server}"
readonly WORKING="${RUNNER_WORKING_DIR:?set RUNNER_WORKING_DIR, the working folder of the runner on Kamado}"
readonly APP=retro-speedlab-runner
readonly RUNNER_USER=10001

source "$(dirname "${BASH_SOURCE[0]}")/../dokku.sh"

dokku() {
    ssh "${HOST}" "$@"
}

ensure_app "${HOST}" "${APP}"
ssh "${SERVER}" "sudo install -d -o ${RUNNER_USER} -g ${RUNNER_USER} ${WORKING}"
dokku storage:mount "${APP}" "${WORKING}:/speedlab/working"
dokku docker-options:add "${APP}" deploy,run "--gpus all --init --shm-size 2g"
dokku resource:limit --memory 6144m "${APP}"
dokku docker-options:add "${APP}" build "--network host"
# Kafka and Tempo live on Kura now; the runner reaches them once the private link of the suite plan is built
dokku network:set "${APP}" attach-post-create
dokku proxy:disable "${APP}"
dokku checks:disable "${APP}"
echo "The secrets sync sets UPLOAD_API_KEY and CLAUDE_CODE_OAUTH_TOKEN within 15 minutes while Kamado answers"
echo "Fill the wheelhouse once from WSL: bash deploy/wheelhouse.sh"
