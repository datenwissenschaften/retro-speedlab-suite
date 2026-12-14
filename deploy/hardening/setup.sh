#!/usr/bin/env bash
set -euo pipefail

readonly HERE="$(cd "$(dirname "$0")" && pwd)"
readonly SERVER="${1:?pass the ssh alias of the server to harden}"
readonly HOME_NETWORK="${HOME_NETWORK:?set HOME_NETWORK, the owner home network in CIDR form}"
readonly PEERS=(
    "${MAIN_SERVER:?set MAIN_SERVER, the ssh alias of Mado, the web server}"
    "${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of Kamado, the GPU server}"
    "${DATA_SERVER:?set DATA_SERVER, the ssh alias of Kura, the data server}"
)
readonly HARDEN=/usr/local/lib/hardening/harden.sh

address() {
    ssh -G "$1" | awk '$1 == "hostname" { print $2 }'
}

[[ "${HOME_NETWORK}" == */* ]] || { echo "HOME_NETWORK must be a network in CIDR form" >&2; exit 1; }
# The servers ssh into each other for deploys, secrets and backups, so none may ban another.
allowed=("${HOME_NETWORK}")
for peer in "${PEERS[@]}"; do
    allowed+=("$(address "${peer}")")
done
ssh "${SERVER}" "sudo install -D --mode=0755 /dev/stdin ${HARDEN}" <"${HERE}/harden.sh"
ssh "${SERVER}" sudo --non-interactive "${HARDEN}" "${allowed[@]@Q}"
