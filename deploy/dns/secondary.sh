#!/usr/bin/env bash
set -euo pipefail

readonly HERE="$(cd "$(dirname "$0")" && pwd)"
readonly PRIMARY="${MAIN_SERVER:?set MAIN_SERVER, the ssh alias of the Main shell, the primary nameserver}"
readonly SECONDARY="${DATA_SERVER:?set DATA_SERVER, the ssh alias of the data server, the secondary nameserver}"
readonly KEY=/etc/nsd/transfer.key
readonly LIBRARY=/usr/local/lib/dns

address() {
    ssh -G "$1" | awk '$1 == "hostname" { print $2 }'
}

install_file() {
    ssh "$1" "sudo install -D --mode=$3 /dev/stdin $2"
}

primary_address="$(address "${PRIMARY}")"
secondary_address="$(address "${SECONDARY}")"
install_file "${PRIMARY}" "${LIBRARY}/zones-to-secondary.awk" 0644 <"${HERE}/zones-to-secondary.awk"
install_file "${PRIMARY}" "${LIBRARY}/primary.sh" 0755 <"${HERE}/primary.sh"
ssh "${PRIMARY}" sudo --non-interactive "${LIBRARY}/primary.sh" "${secondary_address}"
# The transfer key goes from server to server through this pipe and is never printed.
ssh "${PRIMARY}" sudo --non-interactive cat "${KEY}" | install_file "${SECONDARY}" "${KEY}" 0600
mapfile -t zones < <(ssh "${PRIMARY}" "awk -f ${LIBRARY}/zones-to-secondary.awk -v list=1 /etc/nsd/nsd.conf")
install_file "${SECONDARY}" "${LIBRARY}/secondary-host.sh" 0755 <"${HERE}/secondary-host.sh"
ssh "${SECONDARY}" sudo --non-interactive "${LIBRARY}/secondary-host.sh" "${secondary_address}" "${primary_address}" \
    "${zones[@]}"
