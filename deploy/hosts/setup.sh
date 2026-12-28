#!/usr/bin/env bash
set -euo pipefail

readonly HERE="$(cd "$(dirname "$0")" && pwd)"
readonly SERVER="${1:?pass the ssh alias of the server}"
readonly LABEL="${2:?pass the server label: mado, kura, kamado or torii}"
readonly LABELS=(mado kura kamado torii)
readonly MAIN_DOKKU=dokku
readonly BACKEND=retro-speedlab-backend
readonly LIBRARY=/usr/local/lib/apps-report
readonly KEY_DIRECTORY=/etc/apps-report
readonly UNITS=/etc/systemd/system
readonly PACKAGES=(curl jq)
# Uptime Kuma runs on Kura, so its reader is installed there in its own venv.
readonly KUMA_SERVER=kura
readonly UPTIME_LIBRARY=/usr/local/lib/uptime-report
# the reader fetches monitors.yaml from main itself
readonly UPTIME_FILES=(kuma.py requirements.txt)
readonly UPTIME_UNITS=(uptime-report.service uptime-report.timer)
# Kura cannot reach the home server behind its router, so the home server beats its Kuma push monitor itself.
readonly HEARTBEAT_SERVER=torii
readonly HEARTBEAT_CONFIG="${KEY_DIRECTORY}/heartbeat"

[[ " ${LABELS[*]} " == *" ${LABEL} "* ]] || { echo "The label must be one of: ${LABELS[*]}" >&2; exit 1; }

# Ubuntu 26.04's uutils install cannot read /dev/stdin, so files arrive through cat.
install_file() {
    local path="$1" mode="$2"
    ssh "${SERVER}" "sudo install -d -m 0755 $(dirname "${path}") \
        && sudo sh -c 'umask 077 && cat > ${path}.new && chmod ${mode} ${path}.new && mv ${path}.new ${path}'"
}

install_uptime_report() {
    local file
    ssh "${SERVER}" sudo --non-interactive env DEBIAN_FRONTEND=noninteractive apt-get install --yes --quiet \
        python3-venv >/dev/null
    for file in "${UPTIME_FILES[@]}"; do install_file "${UPTIME_LIBRARY}/${file}" 0644 <"${HERE}/uptime/${file}"; done
    for file in "${UPTIME_UNITS[@]}"; do install_file "${UNITS}/${file}" 0644 <"${HERE}/uptime/${file}"; done
    ssh "${SERVER}" "sudo python3 -m venv --clear ${UPTIME_LIBRARY}/venv \
        && sudo ${UPTIME_LIBRARY}/venv/bin/pip install --quiet --no-deps --require-hashes \
            --requirement ${UPTIME_LIBRARY}/requirements.txt \
        && sudo systemctl daemon-reload && sudo systemctl start uptime-report.service \
        && sudo systemctl enable --now uptime-report.timer"
    echo "${SERVER} reports Uptime Kuma's monitors every five minutes."
}

install_heartbeat() {
    ssh "${SERVER}" "sudo test -s ${HEARTBEAT_CONFIG}" || {
        echo "Write url = \"<push URL of the Kuma push monitor Heartbeat ${LABEL}>\" to ${HEARTBEAT_CONFIG} first" >&2
        exit 1
    }
    install_file /etc/cron.d/heartbeat 0644 <"${HERE}/heartbeat"
    echo "${SERVER} beats Uptime Kuma every minute while its own DNS answers."
}

ssh "${SERVER}" sudo --non-interactive env DEBIAN_FRONTEND=noninteractive apt-get install --yes --quiet \
    "${PACKAGES[@]}" >/dev/null
ssh "${SERVER}" "sudo install -d -m 0700 ${KEY_DIRECTORY}"
ssh "${MAIN_DOKKU}" config:get "${BACKEND}" UPLOAD_API_KEY | install_file "${KEY_DIRECTORY}/upload-key" 0600
install_file "${LIBRARY}/apps-report.sh" 0755 <"${HERE}/apps-report.sh"
install_file "${UNITS}/apps-report@.service" 0644 <"${HERE}/apps-report@.service"
install_file "${UNITS}/apps-report@.timer" 0644 <"${HERE}/apps-report@.timer"
ssh "${SERVER}" "sudo systemctl daemon-reload && sudo systemctl start apps-report@${LABEL}.service \
    && sudo systemctl enable --now apps-report@${LABEL}.timer"
echo "${SERVER} reports its apps as ${LABEL} every minute."
[[ "${LABEL}" != "${KUMA_SERVER}" ]] || install_uptime_report
[[ "${LABEL}" != "${HEARTBEAT_SERVER}" ]] || install_heartbeat
