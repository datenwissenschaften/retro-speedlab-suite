#!/usr/bin/env bash
set -euo pipefail

readonly SERVER="${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of the Home Lab, the GPU server}"
readonly DOKKU_HOST="${RUNNER_DOKKU:?set RUNNER_DOKKU, the ssh alias of the Home Lab dokku}"
readonly APP=retro-speedlab-maintainer
readonly WORKSPACE="${SPEEDLAB_DIR:?set SPEEDLAB_DIR, the Home Lab folder of the autodeploy, the clones and the maintainer}/maintainer"
readonly CACHE="${FASTDATA_DIR:?set FASTDATA_DIR, the data disk of the Home Lab}/maintainer/cache"
readonly SEARCH_WORKING="${RUNNER_WORKING_DIR:?set RUNNER_WORKING_DIR, the working folder of the runner on the GPU server}"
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
dokku storage:mount "${APP}" "${SEARCH_WORKING}:/signals/working:ro"
dokku storage:mount "${APP}" "${CACHE}:/workspace/agent/cache"
dokku docker-options:add "${APP}" deploy,run "--oom-score-adj=1000 --cpus=4"
dokku docker-options:add "${APP}" build "--network host"
dokku proxy:disable "${APP}"
dokku checks:disable "${APP}"
echo "Set the Claude token once: ssh ${DOKKU_HOST} config:set --no-restart ${APP} CLAUDE_CODE_OAUTH_TOKEN=<token>"
echo "Enable device code login in the ChatGPT security settings, then sign Codex in once for the article covers: ssh -t ${DOKKU_HOST} run ${APP} codex login --device-auth"
echo "Sign Codex in once more for the coding sessions and reviews: ssh -t ${DOKKU_HOST} run ${APP} codex-as-agent login --device-auth"
echo "Set the GitHub token once: ssh ${DOKKU_HOST} config:set --no-restart ${APP} GITHUB_TOKEN=<token>"
echo "Set the Discord inbox once: ssh ${DOKKU_HOST} config:set --no-restart ${APP} DISCORD_BOT_TOKEN=<token> DISCORD_MAINTAINER_CHANNEL=<channel id> DISCORD_OWNER_ID=<user id> DISCORD_PROMOTION_CHANNEL=<promotion channel id>"
echo "Vaultwarden syncs BACKEND_API_KEY (the value of UPLOAD_API_KEY) and REPO_STEWARD_CONFIG=/app/steward.yaml for repo-steward; see deploy/autodeploy/secrets.yaml"
