#!/usr/bin/env bash
set -euo pipefail
shopt -s inherit_errexit

readonly API_URL=https://api.retrospeedlab.com
readonly KEY_FILE=/etc/apps-report/upload-key
# Dokku names its containers <app>.<process type>.<number>; a deploy's temporary containers carry a suffix.
readonly SNAPSHOT='
def rows: split("\n") | map(select(. != "") | split("\t"));
def process: "^[a-z0-9-]+\\.[a-z0-9_-]+\\.[0-9]+$";
def app: sub("\\.[^.]+\\.[0-9]+$"; "");
def bytes: capture("^(?<n>[0-9.]+)(?<u>[A-Za-z]+)$")
    | (.n | tonumber) * {"B": 1, "kB": 1e3, "KiB": 1024, "MB": 1e6, "MiB": 1048576, "GB": 1e9,
        "GiB": 1073741824, "TB": 1e12, "TiB": 1099511627776}[.u] | floor;
($containers | rows | map(select(.[0] | test(process)) | {app: (.[0] | app), running: (.[1] == "running")}))
    as $processes
| ($stats | rows | map(select((.[0] | test(process)) and (.[1] | test("^[0-9.]+%$")))
    | {app: (.[0] | app), cpu: (.[1] | rtrimstr("%") | tonumber), memory: (.[2] | split(" / ")[0] | bytes)}))
    as $usage
| {apps: [$apps | rows[] | .[0] as $name
    | [$processes[] | select(.app == $name)] as $own | [$usage[] | select(.app == $name)] as $use | {
        name: $name,
        running: any($own[]; .running),
        processes: ($own | length),
        cpu_percent: ([0, $use[].cpu] | add),
        memory_bytes: ([0, $use[].memory] | add),
        domains: (.[1] | split(" ") | map(select(. != "")))
    }]}'

apps() {
    local names app domains
    names="$(dokku --quiet apps:list)"
    for app in ${names}; do
        domains="$(dokku domains:report "${app}" --domains-app-vhosts)"
        printf '%s\t%s\n' "${app}" "${domains}"
    done
}

snapshot() {
    local apps containers stats
    apps="$(apps)"
    containers="$(docker ps --all --filter label=com.dokku.app-name --format '{{.Names}}\t{{.State}}')"
    stats="$(docker stats --no-stream --format '{{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}')"
    jq --null-input --compact-output --arg apps "${apps}" --arg containers "${containers}" --arg stats "${stats}" \
        "${SNAPSHOT}"
}

main() {
    local host="${1:?pass the server label: mado, kura or kamado}" body
    body="$(snapshot)"
    curl --fail --silent --show-error --output /dev/null --max-time 20 --request PUT \
        --header @<(printf 'X-API-Key: %s\n' "$(<"${KEY_FILE}")") --header 'Content-Type: application/json' \
        --data-binary @- "${API_URL}/hosts/${host}/apps" <<<"${body}"
}

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi
