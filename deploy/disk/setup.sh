#!/usr/bin/env bash
set -euo pipefail

readonly HERE="$(cd "$(dirname "$0")" && pwd)"
source "${HERE}/../autodeploy/report.sh"

readonly MAIN="${MAIN_SERVER:?set MAIN_SERVER, the ssh alias of the Main shell}"
readonly HOME_LAB="${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of the Home Lab, the GPU server}"
readonly MAIN_DOKKU=dokku
readonly LIBRARY=/usr/local/lib/disk-watch
readonly STATE=/var/lib/disk-watch
readonly PACKAGES=(curl jq)

install_file() {
    ssh "$1" "sudo install -D --owner=root --group=root --mode=$3 /dev/stdin $2"
}

install_watch() {
    local server="$1" name="$2" dsn="$3"
    ssh "${server}" "sudo test -s ${STATE}/push-url" || {
        echo "Write the push URL of the Uptime Kuma push monitor Disk ${name} to ${STATE}/push-url on ${name} first" >&2
        exit 1
    }
    ssh "${server}" sudo --non-interactive env DEBIAN_FRONTEND=noninteractive apt-get install --yes --quiet \
        "${PACKAGES[@]}" >/dev/null
    ssh "${server}" "sudo chmod 0700 ${STATE}"
    install_file "${server}" "${STATE}/dsn" 0600 <<<"${dsn}"
    install_file "${server}" "${LIBRARY}/report.sh" 0644 <"${HERE}/../autodeploy/report.sh"
    install_file "${server}" "${LIBRARY}/disk-watch.sh" 0755 <"${HERE}/disk-watch.sh"
    sed "s|{{HOST}}|${name}|" "${HERE}/cron" | install_file "${server}" /etc/cron.d/disk-watch 0644
    ssh "${server}" "sudo systemd-cat --identifier=disk-watch ${LIBRARY}/disk-watch.sh ${name}"
}

dsn="$(ssh "${MAIN_DOKKU}" config:get "${OPS_APP}" "${OPS_DSN}")"
install_watch "${MAIN}" main "${dsn}"
install_watch "${HOME_LAB}" home-lab "${dsn}"
echo "The disk watch runs every 10 minutes on main and home-lab."
