#!/usr/bin/env bash
set -euo pipefail

readonly SERVER="${DATA_SERVER:?set DATA_SERVER, the ssh alias of Kura, the data server}"
readonly DOKKU_HOST="${DATA_DOKKU:?set DATA_DOKKU, the ssh alias of the dokku on Kura}"
readonly APP=retro-speedlab-maintainer
readonly WORKSPACE="${SPEEDLAB_DIR:?set SPEEDLAB_DIR, the folder on Kura of the autodeploy, the clones and the maintainer}/maintainer"
readonly CACHE="${FASTDATA_DIR:?set FASTDATA_DIR, the data disk of Kura}/maintainer/cache"
readonly RUNNER_SIGNALS="${RUNNER_SIGNALS_DIR:?set RUNNER_SIGNALS_DIR, the copy of the runner signal files on Kura}"
readonly MAINTAINER_UID=10001
readonly AGENT_UID=10002

source "$(dirname "${BASH_SOURCE[0]}")/../dokku.sh"

dokku() {
    ssh "${DOKKU_HOST}" "$@"
}

ssh "${SERVER}" sudo install --directory --owner="${MAINTAINER_UID}" --group="${MAINTAINER_UID}" "${WORKSPACE}"
ssh "${SERVER}" sudo install --directory --owner="${AGENT_UID}" --group="${AGENT_UID}" "${WORKSPACE}/agent" "${CACHE}"
ssh "${SERVER}" sudo install --directory --mode=0700 --owner="${MAINTAINER_UID}" --group="${MAINTAINER_UID}" "${WORKSPACE}/codex"
ensure_app "${DOKKU_HOST}" "${APP}"
dokku storage:mount "${APP}" "${WORKSPACE}:/workspace"
dokku storage:mount "${APP}" "${RUNNER_SIGNALS}:/signals/working:ro"
dokku storage:mount "${APP}" "${CACHE}:/workspace/agent/cache"
dokku docker-options:add "${APP}" deploy,run "--oom-score-adj=1000 --cpus=4"
# Its Spark test runs swapped Kura until every app on it hung, so it gets a hard cap with no swap.
dokku resource:limit --memory 6144m --memory-swap 6144m "${APP}"
dokku docker-options:add "${APP}" build "--network host"
dokku proxy:disable "${APP}"
dokku checks:disable "${APP}"
echo "Set the Claude token once: ssh ${DOKKU_HOST} config:set --no-restart ${APP} CLAUDE_CODE_OAUTH_TOKEN=<token>"
echo "Enable device code login in the ChatGPT security settings, then sign Codex in once for the article covers: ssh -t ${DOKKU_HOST} run ${APP} codex login --device-auth"
echo "Set the GitHub token once: ssh ${DOKKU_HOST} config:set --no-restart ${APP} GITHUB_TOKEN=<token>"
echo "Vaultwarden syncs BACKEND_API_KEY (the value of UPLOAD_API_KEY), DISCORD_BOT_TOKEN and DISCORD_OWNER_ID for repo-steward; see deploy/autodeploy/secrets.yaml"
echo "Set the id of the owner's private channel once, here and on the backend: ssh ${DOKKU_HOST} config:set --no-restart ${APP} DISCORD_STEWARD_CHANNEL=<channel id>"
