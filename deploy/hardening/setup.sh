#!/usr/bin/env bash
set -euo pipefail

readonly HERE="$(cd "$(dirname "$0")" && pwd)"
readonly SERVER="${1:?pass the ssh alias of the server to harden}"
readonly PEERS=(
    "${MAIN_SERVER:?set MAIN_SERVER, the ssh alias of Mado, the web server}"
    "${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of Kamado, the GPU server}"
    "${DATA_SERVER:?set DATA_SERVER, the ssh alias of Kura, the data server}"
)
readonly HARDEN=/usr/local/lib/hardening/harden.sh

address() {
    ssh -G "$1" | awk '$1 == "hostname" { print $2 }'
}

# The servers ssh into each other for deploys, secrets and backups, so none may ban another.
# A home connection's range is shared with strangers, so it is never on this list.
allowed=()
for peer in "${PEERS[@]}"; do
    allowed+=("$(address "${peer}")")
done
ssh "${SERVER}" "sudo install -D --mode=0755 /dev/stdin ${HARDEN}" <"${HERE}/harden.sh"
ssh "${SERVER}" sudo --non-interactive "${HARDEN}" "${allowed[@]@Q}"
