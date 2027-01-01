#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
readonly HERE
source "${HERE}/../dokku.sh"

readonly LIBRARY=/usr/local/lib/dokku-error-pages
readonly HOOK=/etc/apt/apt.conf.d/99dokku-error-pages

(($# > 0)) || { echo "usage: setup.sh <ssh-alias>..." >&2; exit 1; }

install_file() {
    ssh "$1" "sudo install -D --owner=root --group=root --mode=$3 /dev/stdin $2"
}

for server in "$@"; do
    for page in "${HERE}"/*-error.html; do
        install_file "${server}" "${LIBRARY}/$(basename "${page}")" 0644 <"${page}"
    done
    install_file "${server}" "${LIBRARY}/restore.sh" 0755 <"${HERE}/restore.sh"
    templated "${HERE}/apt-hook.conf" "LIBRARY=${LIBRARY}" | install_file "${server}" "${HOOK}" 0644
    ssh "${server}" "sudo ${LIBRARY}/restore.sh" </dev/null
    echo "${server} serves my error pages and restores them after every Dokku update"
done
