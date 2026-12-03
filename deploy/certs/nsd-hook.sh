#!/usr/bin/env bash
set -euo pipefail

readonly ZONES=/etc/nsd/zones
readonly TTL=300
readonly SETTLE_SECONDS=5
readonly SERIAL_LINE='^[[:space:]]*[0-9]+[[:space:]]*;[[:space:]]*serial'
readonly BACKUP=before-wildcard-certs
TEMP=""

fail() {
    echo "nsd-hook: $1" >&2
    exit 1
}

zone_of() {
    local name="$1" file zone best=""
    for file in "${ZONES}"/*.zone; do
        zone="$(basename "${file}" .zone)"
        if [[ ("${name}" == "${zone}" || "${name}" == *".${zone}") && ${#zone} -gt ${#best} ]]; then
            best="${zone}"
        fi
    done
    [[ -n "${best}" ]] || fail "no zone in ${ZONES} holds ${name}"
    echo "${best}"
}

next_serial() {
    local current="$1" today
    today="$(date +%Y%m%d)00"
    if ((10#${current} >= 10#${today})); then
        echo $((10#${current} + 1))
    else
        echo "${today}"
    fi
}

has_record() {
    grep --quiet --line-regexp --fixed-strings -- "$2" "$1"
}

rewrite() {
    local action="$1" file="$2" record="$3" serial
    serial="$(awk -v line="${SERIAL_LINE}" '$0 ~ line { print $1; exit }' "${file}")"
    [[ -n "${serial}" ]] || fail "no line '<number> ; serial' in ${file}"
    serial="$(next_serial "${serial}")"
    awk -v line="${SERIAL_LINE}" -v serial="${serial}" -v action="${action}" -v record="${record}" '
        !bumped && $0 ~ line { sub(/[0-9]+/, serial); bumped = 1 }
        action == "cleanup" && $0 == record { next }
        { print }
        END { if (action == "present") print record }
    ' "${file}"
}

main() {
    (($# == 3)) || fail "usage: nsd-hook.sh present|cleanup <fqdn> <value>"
    local action="$1" name="${2%.}" value="$3" zone file record
    [[ "${action}" == present || "${action}" == cleanup ]] || fail "unknown action ${action}"
    [[ "${name}" =~ ^[A-Za-z0-9._-]+$ ]] || fail "invalid record name ${name}"
    [[ "${value}" =~ ^[A-Za-z0-9_-]+$ ]] || fail "invalid record value ${value}"
    zone="$(zone_of "${name}")"
    file="${ZONES}/${zone}.zone"
    record="${name}. ${TTL} IN TXT \"${value}\""
    if [[ "${action}" == present ]] && has_record "${file}" "${record}"; then return; fi
    if [[ "${action}" == cleanup ]] && ! has_record "${file}" "${record}"; then return; fi
    TEMP="$(mktemp "${file}.XXXXXX")"
    cp --preserve=mode,ownership "${file}" "${TEMP}"
    rewrite "${action}" "${file}" "${record}" >"${TEMP}"
    nsd-checkzone "${zone}" "${TEMP}" >&2 || fail "nsd-checkzone rejected the ${action} of ${record}"
    [[ -e "${file}.${BACKUP}" ]] || cp --preserve=all "${file}" "${file}.${BACKUP}"
    mv "${TEMP}" "${file}"
    nsd-control reload "${zone}" >&2 || fail "nsd-control could not reload ${zone}"
    if [[ "${action}" == present ]]; then
        sleep "${SETTLE_SECONDS}"
    fi
}

trap 'rm -f "${TEMP}"' EXIT
main "$@"
