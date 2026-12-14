#!/usr/bin/env bash
set -euo pipefail

readonly BACKUP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly DOKKU="{{DOKKU}}"

source "${BACKUP_DIR}/restic.sh"
source "${BACKUP_DIR}/report.sh"

readonly SCRATCH_ROOT="{{FASTDATA_DIR}}/backups"
readonly DATABASE_DUMP="${STAGING}/postgres/mado-retro-speedlab-db.sql"
readonly POSTGRES_IMAGE="postgres:18"
readonly SCRATCH_CONTAINER="backup-restore-test"
readonly READY_CHECKS=30
readonly READY_EVERY_SECONDS=2
readonly ALERT="restore_test_failed"
readonly COUNT_TABLES="select count(*) from information_schema.tables where table_schema = 'public'"

scratch_psql() {
    sudo -n docker exec --interactive "${SCRATCH_CONTAINER}" psql --username postgres --set ON_ERROR_STOP=1 --quiet "$@"
}

wait_for_postgres() {
    local check
    for ((check = 0; check < READY_CHECKS; check++)); do
        sudo -n docker exec "${SCRATCH_CONTAINER}" pg_isready --username postgres --quiet && return 0
        sleep "${READY_EVERY_SECONDS}"
    done
    return 1
}

start_scratch_postgres() {
    remove_scratch_database
    sudo -n docker run --detach --rm --name "${SCRATCH_CONTAINER}" --network none \
        --env POSTGRES_HOST_AUTH_METHOD=trust "${POSTGRES_IMAGE}" >/dev/null
    wait_for_postgres
}

restore_postgres() {
    local work="$1" tables
    restic dump --host "${HOST}" --tag postgres latest "${DATABASE_DUMP}" >"${work}/database.sql"
    scratch_psql --command "create database scratch"
    scratch_psql --dbname scratch --output /dev/null <"${work}/database.sql"
    tables="$(scratch_psql --dbname scratch --tuples-only --no-align --command "${COUNT_TABLES}")"
    ((tables > 0))
    log "Postgres: retro-speedlab-db restored into a scratch database with ${tables} tables"
}

vaultwarden_value() {
    sqlite3 -readonly "$1/db.sqlite3" "$2"
}

restore_vaultwarden() {
    local work="$1" restored="$1/vaultwarden${STAGING}/vaultwarden"
    restic restore --host "${HOST}" --tag vaultwarden latest --target "${work}/vaultwarden" >/dev/null
    [[ "$(vaultwarden_value "${restored}" "pragma integrity_check")" == ok ]]
    (($(vaultwarden_value "${restored}" "select count(*) from users") > 0))
    (($(vaultwarden_value "${restored}" "select count(*) from ciphers") > 0))
    openssl pkey -noout -in "${restored}/rsa_key.pem"
    log "Vaultwarden: the restored database passes its integrity check and holds users and ciphers, and its key opens"
}

remove_scratch_database() {
    sudo -n docker rm --force "${SCRATCH_CONTAINER}" >/dev/null 2>&1 || true
}

clean_up() {
    remove_scratch_database
    rm -rf "$1"
}

check() {
    local work
    work="$(mktemp --directory "${SCRATCH_ROOT}/restore-test.XXXXXX")"
    trap "clean_up ${work}" EXIT
    start_scratch_postgres
    restore_postgres "${work}"
    restore_vaultwarden "${work}"
}

main() {
    if "$0" check; then
        echo "ok $(date -u +%Y-%m-%d)" >"${RESTORE_RESULT}"
        log "restore test passed"
        return
    fi
    echo "failed $(date -u +%Y-%m-%d)" >"${RESTORE_RESULT}"
    log "restore test failed"
    report_ops "${ALERT}" "${HOST}" "Monthly restore test failed" \
        "Restoring the Dropbox backup failed. See restore-test.log on Kura." \
        || log "the failure was not reported to Bugsink"
    return 1
}

run() {
    case "$1" in
    all) main ;;
    check) check ;;
    *) echo "Unknown step $1" >&2 && return 2 ;;
    esac
}

[[ "${BASH_SOURCE[0]}" != "${0}" ]] || run "$1"
