#!/usr/bin/env bash
set -euo pipefail

readonly HERE="$(cd "$(dirname "$0")" && pwd)"
source "${HERE}/vaultwarden.sh"

readonly MAIN="${MAIN_SERVER:?set MAIN_SERVER, the ssh alias of the Main shell}"
readonly VAULT_HOST="${VAULT_HOST:?set VAULT_HOST, the host name of Vaultwarden}"
readonly MAIN_DOKKU=dokku
readonly LIBRARY=/usr/local/lib/vaultwarden
readonly OWNER="${VAULTWARDEN_OWNER_EMAIL:?set VAULTWARDEN_OWNER_EMAIL, the email of the Vaultwarden owner account}"
readonly PACKAGES=(fail2ban sqlite3 jq)
readonly LOG_OPTIONS="--log-driver journald --log-opt tag=${JAIL}"
readonly SETTINGS=(
    SIGNUPS_ALLOWED=false INVITATIONS_ALLOWED=false PASSWORD_HINTS_ALLOWED=false SHOW_PASSWORD_HINT=false
    SENDS_ALLOWED=false EMERGENCY_ACCESS_ALLOWED=false
    LOGIN_RATELIMIT_SECONDS=60 LOGIN_RATELIMIT_MAX_BURST=5 ADMIN_RATELIMIT_SECONDS=300 ADMIN_RATELIMIT_MAX_BURST=3
    IP_HEADER=X-Forwarded-For "ORG_CREATION_USERS=${OWNER}" LOG_LEVEL=info
)

install_file() {
    ssh "${MAIN}" "sudo install -D --owner=root --group=root --mode=$2 /dev/stdin $1" <"$3"
}

changed_settings() {
    local setting
    for setting in "${SETTINGS[@]}"; do
        [[ "$(ssh "${MAIN_DOKKU}" config:get "${APP}" "${setting%%=*}")" == "${setting#*=}" ]] || echo "${setting}"
    done
}

configure_app() {
    local changed logged
    mapfile -t changed < <(changed_settings)
    logged="$(ssh "${MAIN_DOKKU}" docker-options:report "${APP}" --docker-options-deploy)"
    if [[ "${logged}" != *"${LOG_OPTIONS}"* ]]; then
        ssh "${MAIN_DOKKU}" logs:set "${APP}" max-size unlimited
        ssh "${MAIN_DOKKU}" docker-options:add "${APP}" deploy "${LOG_OPTIONS}"
    fi
    if ((${#changed[@]} > 0)); then
        ssh "${MAIN_DOKKU}" config:set "${APP}" "${changed[@]}"
    elif [[ "${logged}" != *"${LOG_OPTIONS}"* ]]; then
        ssh "${MAIN_DOKKU}" ps:restart "${APP}"
    fi
}

peers_are_ignored() {
    ssh "${MAIN}" sudo python3 -I - "${JAIL}" <<'PYTHON'
import ipaddress, subprocess, sys
def lines(*command): return subprocess.run(command, capture_output=True, text=True, check=True).stdout.splitlines()
ignored = [ipaddress.ip_network(line.split()[-1], strict=False) for line in lines("fail2ban-client", "get", sys.argv[1], "ignoreip")[1:]]
peers = [ipaddress.ip_address(line.split()[1].rsplit(":", 1)[0].strip("[]")) for line in lines("wg", "show", "wg0", "endpoints") if "(none)" not in line]
exposed = [str(peer) for peer in peers if not any(peer in network for network in ignored)]
if exposed: sys.exit(f"fail2ban could ban the WireGuard peers {exposed}: add them to ignoreip in /etc/fail2ban/jail.local")
PYTHON
}

ssh "${MAIN}" sudo --non-interactive env DEBIAN_FRONTEND=noninteractive apt-get install --yes --quiet "${PACKAGES[@]}" >/dev/null
ssh "${MAIN}" "sudo test -s ${STATE}/dsn" || {
    echo "Write the DSN of the Bugsink project datenwissenschaften-infrastructure to ${STATE}/dsn on Main first" >&2
    exit 1
}
ssh "${MAIN}" "sudo test -s ${STATE}/push-url" || {
    echo "Write the push URL of the Uptime Kuma push monitor Vaultwarden watch to ${STATE}/push-url on Main first" >&2
    exit 1
}
ssh "${MAIN}" "sudo chown root:root ${DATA} && sudo chmod 0700 ${DATA} ${STATE}"
install_file "${EXPORT}" 0755 "${HERE}/export.sh"
install_file "${LIBRARY}/report.sh" 0644 "${HERE}/../autodeploy/report.sh"
install_file "${LIBRARY}/vaultwarden.sh" 0755 <(sed "s|{{VAULT_HOST}}|${VAULT_HOST}|" "${HERE}/vaultwarden.sh")
for script in watch.sh update.sh; do
    install_file "${LIBRARY}/${script}" 0755 "${HERE}/${script}"
done
install_file "/etc/fail2ban/filter.d/${JAIL}.conf" 0644 "${HERE}/fail2ban-filter.conf"
install_file "/etc/fail2ban/jail.d/${JAIL}.local" 0644 "${HERE}/fail2ban-jail.conf"
configure_app
ssh "${MAIN}" "sudo fail2ban-client reload && sudo fail2ban-client status ${JAIL} >/dev/null"
peers_are_ignored || { ssh "${MAIN}" sudo fail2ban-client stop "${JAIL}"; exit 1; }
ssh "${MAIN}" "sudo test -s ${STATE}/since || date -u +%s | sudo tee ${STATE}/since >/dev/null"
install_file /etc/cron.d/vaultwarden 0644 "${HERE}/cron"
echo "Vaultwarden on Main: fail2ban jail ${JAIL}, alerts every 15 minutes and the weekly update are installed."
