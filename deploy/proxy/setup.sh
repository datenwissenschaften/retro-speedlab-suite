#!/usr/bin/env bash
set -euo pipefail

readonly SERVERS=(
    "${MAIN_SERVER:?set MAIN_SERVER, the ssh alias of Mado, the web server}"
    "${DATA_SERVER:?set DATA_SERVER, the ssh alias of Kura, the data server}"
)
readonly LISTENER=dokku-event-listener

# Docker restarts a crashed app container on a new address; the listener rebuilds its nginx upstream.
for server in "${SERVERS[@]}"; do
    ssh "${server}" sudo --non-interactive env DEBIAN_FRONTEND=noninteractive apt-get install --yes --quiet \
        "${LISTENER}" >/dev/null
    ssh "${server}" sudo --non-interactive systemctl enable --now "${LISTENER}"
    ssh "${server}" systemctl is-active --quiet "${LISTENER}"
done
echo "Dokku rebuilds the proxy of every app container Docker restarts on Mado and Kura."
