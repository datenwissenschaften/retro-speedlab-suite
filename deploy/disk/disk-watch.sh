#!/usr/bin/env bash
set -euo pipefail

source "$(dirname "${BASH_SOURCE[0]}")/report.sh"

readonly STATE=/var/lib/disk-watch
readonly FULL_PERCENT=85
readonly CRITICAL_PERCENT=90
readonly ALERT=disk_full
readonly LOCAL_DISKS=(--local --output="pcent,target" --exclude-type=tmpfs --exclude-type=devtmpfs
    --exclude-type=overlay --exclude-type=squashfs --exclude-type=efivarfs)

usage() {
    df "${LOCAL_DISKS[@]}" | tail -n +2 | tr -d '%'
}

over() {
    local limit="$1" percent mount
    while read -r percent mount; do
        ((percent < limit)) || echo "${mount} ${percent}%"
    done <<<"$2" | paste -sd ';' | sed 's/;/; /g'
}

heartbeat() {
    local url
    url="$(<"${STATE}/push-url")"
    curl --fail --silent --show-error --output /dev/null --max-time 15 --get --data-urlencode "status=$1" \
        --data-urlencode "msg=$2" "${url%%\?*}"
}

finish() {
    local status=$?
    ((status == 0)) || heartbeat down "disk-watch.sh failed with exit code ${status}, see journalctl -t disk-watch"
}

main() {
    local host="${1:?pass the server name, main or home-lab}" disks full critical
    disks="$(usage)"
    full="$(over "${FULL_PERCENT}" "${disks}")"
    critical="$(over "${CRITICAL_PERCENT}" "${disks}")"
    if [[ -z "${full}" ]]; then
        rm -f "${STATE}/full"
        heartbeat up "every disk is under ${FULL_PERCENT}%"
        return
    fi
    # A deploy's build fills a disk for one sample; only a second full sample in a row is down.
    if [[ -e "${STATE}/full" ]]; then
        heartbeat down "${host}: ${full}"
    else
        touch "${STATE}/full"
        heartbeat up "${host}: ${full} for one sample"
    fi
    [[ -z "${critical}" ]] || report_event "$(<"${STATE}/dsn")" "${ALERT}" "${host}" "Disk almost full" \
        "Disks of ${host} at ${CRITICAL_PERCENT}% or more: ${critical}"
}

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    trap finish EXIT
    main "$@"
fi
