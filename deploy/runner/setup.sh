#!/usr/bin/env bash
set -euo pipefail

readonly HOST="${RUNNER_DOKKU:?set RUNNER_DOKKU, the ssh alias of the dokku on Kamado, the GPU server}"
readonly WORKING="${RUNNER_WORKING_DIR:?set RUNNER_WORKING_DIR, the working folder of the runner on Kamado}"
readonly APP=retro-speedlab-runner
readonly RUNNER_USER=10001

source "$(dirname "${BASH_SOURCE[0]}")/../dokku.sh"

dokku() {
    ssh "${HOST}" "$@"
}

# Kura has only Dokku on Kamado, so the owner makes the working folder before the first deploy
echo "Once, as the owner on Kamado, before the first deploy: sudo install -d -o ${RUNNER_USER} -g ${RUNNER_USER} ${WORKING}"
ensure_app "${HOST}" "${APP}"
dokku storage:mount "${APP}" "${WORKING}:/speedlab/working"
dokku docker-options:add "${APP}" deploy,run "--gpus all --init --shm-size 2g"
dokku resource:limit --memory 6144m "${APP}"
# Kafka and Tempo live on Kura; deploy.sh gives the runner their WireGuard addresses and its build the wheelhouse
dokku network:set "${APP}" attach-post-create
dokku proxy:disable "${APP}"
dokku checks:disable "${APP}"
echo "The secrets sync sets UPLOAD_API_KEY and CLAUDE_CODE_OAUTH_TOKEN within 15 minutes while Kamado answers"
echo "Fill the wheelhouse on Kura once from WSL: bash deploy/wheelhouse.sh"
