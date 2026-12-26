#!/usr/bin/env bash
set -euo pipefail
shopt -s inherit_errexit nullglob

readonly API_URL=https://api.retrospeedlab.com
readonly KEY_FILE=/etc/apps-report/upload-key
readonly SERVICES=/var/lib/dokku/services
readonly USER_CRONTABS=/var/spool/cron/crontabs
readonly SYSTEM_CRONTABS=/etc/cron.d
readonly UNITS=(nginx nsd crowdsec crowdsec-firewall-bouncer fail2ban docker postgresql redis-server wg-quick@wg0
    beszel-agent pihole-FTL unbound containerd cron dokku-event-listener systemd-resolved)
# shortcut: a job's last log line mentioning a failure or error marks its run failed; exit codes would need a wrapper
readonly FAILED_LINE='fail|error'
readonly DOKKU_WORD='^[a-z0-9][a-z0-9:-]*$'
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
# systemctl show prints one block of Key=Value lines per unit.
readonly SYSTEM='
def rows: split("\n") | map(select(. != "") | split("\t"));
def blocks: split("\n\n") | map(split("\n") | map(select(. != "") | capture("^(?<key>[^=]+)=(?<value>.*)$"))
    | from_entries) | map(select(.Id != null));
def moment: if . == 0 then null else floor | todate end;
# systemd names a run that its start condition skipped on purpose exec-condition, which is no failure
def outcome: if . == "exec-condition" then "skipped" else . end;
($units | blocks) as $units
| ($results | blocks | map({key: .Id, value: .Result}) | from_entries) as $results
| ($containers | rows | map(select(.[1] == "running") | .[0])) as $running
| {
    services: [$services | rows[] | {
        name: .[1], plugin: .[0], running: (("dokku.\(.[0]).\(.[1])") as $c | any($running[]; . == $c)),
        data_bytes: (.[2] | tonumber), links: (.[3] | split(" ") | map(select(. != "")))}],
    units: [$units[] | select(.LoadState != "not-found") | {
        name: (.Id | rtrimstr(".service")), state: .ActiveState, enabled: (.UnitFileState | startswith("enabled"))}],
    timers: [$timers | fromjson[] | select(.activates != null) | {
        name: (.unit | rtrimstr(".timer")), last_run: ((.last // 0) / 1e6 | moment),
        result: ($results[.activates] | outcome)}],
    jobs: [$jobs | rows[] | {
        name: .[1], schedule: .[0], last_run: (if .[2] == "" then null else .[2] | tonumber | moment end),
        failed: (if .[3] == "" then null else .[3] == "true" end)}]
}'

apps() {
    local names app domains
    # the home server runs Docker without Dokku, so it has no Dokku apps to report
    command -v dokku >/dev/null || return 0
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

services() {
    local directory plugin size links
    for directory in "${SERVICES}"/*/*/; do
        directory="${directory%/}"
        plugin="$(basename "$(dirname "${directory}")")"
        size="$(du --summarize --bytes "${directory}/data" | cut --fields=1)"
        links="$(paste --serial --delimiters=' ' "${directory}/LINKS")"
        printf '%s\t%s\t%s\t%s\n' "${plugin}" "$(basename "${directory}")" "${size}" "${links}"
    done
}

# A Dokku job keeps its subcommand and app, which hold no secrets: dokku cron:run <app>.
dokku_job() {
    local name=dokku
    shift
    while (($# > 0)) && [[ "${name}" != *' '*' '* && "$1" =~ ${DOKKU_WORD} ]]; do
        name+=" $1"
        shift
    done
    echo "${name}"
}

# One line per cron entry: the schedule, the command's name without its arguments, and the outcome its log shows.
job() {
    local schedule="$1" name="" log="" word last_run="" failed=""
    shift
    [[ "${1:-}" != dokku ]] || name="$(dokku_job "$@")"
    local first="${1:-}"
    while (($# > 0)); do
        word="$1"
        shift
        case "${word}" in
        *'>')
            [[ -n "${log}" ]] || log="${1:-}"
            shift $(($# > 0))
            ;;
        *'>'/*) [[ -n "${log}" ]] || log="${word##*>}" ;;
        /* | ./*) [[ -n "${name}" ]] || name="$(basename "${word}")" ;;
        esac
    done
    [[ -n "${name}" ]] || name="${first}"
    if [[ -f "${log}" ]]; then
        last_run="$(stat --format=%Y "${log}")"
        failed=false
        if grep --quiet --ignore-case --extended-regexp "${FAILED_LINE}" <<<"$(tail --lines=1 "${log}")"; then
            failed=true
        fi
    fi
    printf '%s\t%s\t%s\t%s\n' "${schedule}" "${name}" "${last_run}" "${failed}"
}

crontab_entries() {
    local file="$1" skip="$2" line words
    while read -r line; do
        read -r -a words <<<"${line}"
        case "${words[0]:-}" in
        @*) job "${words[0]}" "${words[@]:1+skip}" ;;
        [0-9*]*) job "${words[*]:0:5}" "${words[@]:5+skip}" ;;
        esac
    done <"${file}"
}

# The jobs a Debian package ships in cron.d are the OS's own, so only the ones the deploy scripts install count.
cron_jobs() {
    local file
    for file in "${USER_CRONTABS}"/*; do crontab_entries "${file}" 0; done
    for file in "${SYSTEM_CRONTABS}"/*; do
        ! dpkg-query --search "${file}" >/dev/null 2>&1 || continue
        crontab_entries "${file}" 1
    done
}

system() {
    local services containers units timers activated results="" jobs
    services="$(services)"
    containers="$(docker ps --all --filter label=dokku=service --format '{{.Names}}\t{{.State}}')"
    units="$(systemctl show --property=Id,LoadState,ActiveState,UnitFileState "${UNITS[@]/%/.service}")"
    timers="$(systemctl list-timers --all --output=json)"
    mapfile -t activated < <(jq --raw-output '.[].activates // empty' <<<"${timers}")
    ((${#activated[@]} == 0)) || results="$(systemctl show --property=Id,Result "${activated[@]}")"
    jobs="$(cron_jobs)"
    jq --null-input --compact-output --arg services "${services}" --arg containers "${containers}" \
        --arg units "${units}" --arg timers "${timers}" --arg results "${results}" --arg jobs "${jobs}" "${SYSTEM}"
}

put() {
    local host="$1" report="$2" body="$3"
    curl --fail --silent --show-error --output /dev/null --max-time 20 --request PUT \
        --header @<(printf 'X-API-Key: %s\n' "$(<"${KEY_FILE}")") --header 'Content-Type: application/json' \
        --data-binary @- "${API_URL}/hosts/${host}/${report}" <<<"${body}"
}

main() {
    local host="${1:?pass the server label: mado, kura, kamado or torii}" apps system
    apps="$(snapshot)"
    system="$(system)"
    put "${host}" apps "${apps}"
    put "${host}" system "${system}"
}

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi
