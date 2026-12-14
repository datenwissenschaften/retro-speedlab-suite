#!/usr/bin/env bash
set -euo pipefail

readonly APP=retro-speedlab-tools
readonly GRAFANA=retro-speedlab-grafana
readonly DOMAIN=tools.retrospeedlab.com
readonly PAGE_LINKS=(
    -e "s|{{UMAMI_URL}}|${UMAMI_URL:?set UMAMI_URL, the web address of Umami}|"
    -e "s|{{BUGSINK_URL}}|${BUGSINK_URL:?set BUGSINK_URL, the web address of Bugsink}|"
    -e "s|{{UPTIME_URL}}|${UPTIME_URL:?set UPTIME_URL, the web address of Uptime Kuma}|"
    -e "s|{{VAULT_HOST}}|${VAULT_HOST:?set VAULT_HOST, the host name of Vaultwarden}|"
    -e "s|{{DISCORD_GUILD_ID}}|${DISCORD_GUILD_ID:?set DISCORD_GUILD_ID, the id of the Discord server}|"
)

source "$(dirname "${BASH_SOURCE[0]}")/apps.sh"
readonly TOOLS_FILES="${APPS_SCRIPTS}/../tools"

dokku() {
    ssh "${KURA_DOKKU}" "$@"
}

ensure_app "${KURA_DOKKU}" "${APP}"
dokku domains:set "${APP}" "${DOMAIN}"
dokku ports:set "${APP}" http:80:5000
dokku resource:limit --memory 16m --cpu 0.1 "${APP}"
bundle="$(mktemp -d)"
trap 'rm -rf "${bundle}"' EXIT
cp "${TOOLS_FILES}/Dockerfile" "${bundle}/"
sed "${PAGE_LINKS[@]}" "${TOOLS_FILES}/index.html" >"${bundle}/index.html"
git -C "${bundle}" init --quiet --initial-branch=main
git -C "${bundle}" add --all
git -C "${bundle}" -c user.name=deploy -c user.email=deploy@retrospeedlab.com commit --quiet --message "owner tools page"
git -C "${bundle}" push --force "${KURA_DOKKU}:${APP}" main
echo "Gate both through the sign-in: bash deploy/lake/dokku/gate-setup.sh ${APP} ${GRAFANA}"
echo "Then point ${DOMAIN} and $(dokku domains:report "${GRAFANA}" --domains-app-vhosts) at Kura and run:"     "ssh ${KURA_DOKKU} letsencrypt:enable ${APP}; ssh ${KURA_DOKKU} letsencrypt:enable ${GRAFANA}"
