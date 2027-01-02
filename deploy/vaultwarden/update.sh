#!/usr/bin/env bash
set -euo pipefail

source "$(dirname "${BASH_SOURCE[0]}")/report.sh"
source "$(dirname "${BASH_SOURCE[0]}")/vaultwarden.sh"

readonly IMAGE=vaultwarden/server
readonly VARIANT=-alpine
readonly RELEASES=https://api.github.com/repos/dani-garcia/vaultwarden/releases/latest
readonly BACKUPS="${STATE}/before-update"
readonly KEPT_BACKUPS=4
readonly VERSION='^[0-9]+\.[0-9]+\.[0-9]+$'
readonly CHECKS=24
readonly CHECK_EVERY_SECONDS=5
step="checking for a release"

deployed() {
    dokku git:report "${APP}" --git-source-image
}

version_of() {
    local tag="${1#"${IMAGE}:"}"
    tag="${tag%%@*}"
    echo "${tag%"${VARIANT}"}"
}

# pinned by digest, so a rebuild never picks up a tag that moved
pinned() {
    local tagged="${IMAGE}:$1${VARIANT}" digest
    docker pull --quiet "${tagged}" >/dev/null
    digest="$(docker image inspect --format '{{index .RepoDigests 0}}' "${tagged}")"
    echo "${tagged}@${digest#*@}"
}

released() {
    curl --fail --silent --show-error --max-time 30 "${RELEASES}" | jq --raw-output .tag_name
}

healthy() {
    local check
    for ((check = 0; check < CHECKS; check++)); do
        if [[ "$(curl --fail --silent --max-time 10 "https://${HOST}/api/version")" == "\"$1\"" ]] \
            && curl --fail --silent --output /dev/null --max-time 10 "https://${HOST}/alive" \
            && curl --fail --silent --output /dev/null --max-time 10 "https://${HOST}/"; then
            return 0
        fi
        sleep "${CHECK_EVERY_SECONDS}"
    done
    return 1
}

back_up() {
    local backup
    backup="${BACKUPS}/$(date -u +%Y%m%dT%H%M%SZ)-$1.tar"
    mkdir -p "${BACKUPS}"
    (umask 077 && "${EXPORT}" >"${backup}")
    printf '%s\n' "${BACKUPS}"/*.tar | head --lines=-"${KEPT_BACKUPS}" | xargs --no-run-if-empty rm --
    echo "${backup}"
}

deploy() {
    if [[ "$(deployed)" == "$1" ]]; then
        dokku ps:rebuild "${APP}"
    else
        dokku git:from-image "${APP}" "$1"
    fi
}

restore() {
    dokku ps:stop "${APP}"
    tar --extract --to-stdout --file "$1" ./db.sqlite3 >"${DATA}/db.sqlite3"
    rm -f "${DATA}/db.sqlite3-wal" "${DATA}/db.sqlite3-shm"
}

finish() {
    local status=$?
    ((status == 0)) || alert vaultwarden_update_failed "Vaultwarden update failed" "Failed while ${step}."
}

main() {
    local image current latest newer backup
    image="$(deployed)"
    current="$(version_of "${image}")"
    latest="$(released)"
    [[ "${current}" =~ ${VERSION} && "${latest}" =~ ${VERSION} ]] || { echo "No versions in '${current}' '${latest}'" >&2; return 1; }
    if [[ "$(printf '%s\n' "${current}" "${latest}" | sort --version-sort | tail -1)" == "${current}" ]]; then
        echo "Vaultwarden ${current} is the latest release"
        return 0
    fi
    step="pulling ${latest}"
    newer="$(pinned "${latest}")"
    step="backing up ${current} before the update"
    backup="$(back_up "${current}")"
    step="updating from ${current} to ${latest}"
    if deploy "${newer}" && healthy "${latest}"; then
        echo "Vaultwarden is updated from ${current} to ${latest}"
        return 0
    fi
    step="rolling back to ${current} and the database from before the update; Vaultwarden may be down"
    restore "${backup}"
    deploy "${image}"
    healthy "${current}"
    step="updating from ${current} to ${latest}; ${current} and its database are back"
    return 1
}

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    trap finish EXIT
    main
fi
