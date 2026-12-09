#!/usr/bin/env bash
set -euo pipefail

readonly BACKUP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly DOKKU="{{DOKKU}}"

source "${BACKUP_DIR}/restic.sh"
source "${BACKUP_DIR}/report.sh"

readonly MAIN="{{MAIN}}"
readonly HOME_LAB_DOKKU="{{RUNNER_DOKKU}}"
readonly BRONZE="{{FASTDATA_DIR}}/lakehouse/data/bronze"
readonly LAKE_BUCKET="retro-speedlab-lake"
readonly LAKE_ENDPOINT="https://lake.retrospeedlab.com"
readonly LAKE_READER="retro-speedlab-backend"
readonly LAKE_COPY=(--quiet --fast-list --transfers 16 --checkers 32)
readonly EXPERIMENTS_CONTAINER="retro-speedlab-experiments-postgres.web.1"
readonly EXPERIMENTS_DATABASE="experiments"
readonly EXPERIMENTS_USER="lakehouse"
readonly POSTGRES_IMAGE="postgres:18"
readonly SUITE_MIRROR="{{SPEEDLAB_DIR}}/autodeploy/retro-speedlab-suite.git"
readonly MASTERS=(web/site/public/images/branding web/site/public/images/brand-kit)
readonly VIDEOS_KEY="${BACKUP_DIR}/videos.key"
readonly VAULTWARDEN_KEY="${BACKUP_DIR}/vaultwarden.key"
readonly TRANSIENT_VIDEOS=(live rotation)
readonly STEPS=(postgres vaultwarden masters videos lake bronze)
readonly UPLOAD_KIB_PER_SECOND=1024
readonly RETENTION=(--keep-daily 7 --keep-weekly 4 --keep-monthly 6)
readonly PRUNE_WEEKDAY=7
# no lab window to keep free any more: a run may use the day, up to just before the next scheduled one
readonly DEADLINE="20:25"
readonly STOP_GRACE="2m"
readonly RESTORE_MAX_DAYS=35
readonly ALERT="backup_failed"
readonly BACKUP_SCHEDULE="30 20 * * *"
readonly BACKUP_LIMIT="24h"
readonly RESTORE_SCHEDULE="30 10 1 * *"
readonly RESTORE_LIMIT="2h"

restic_backup() {
    local tag="$1" directory="$2"
    restic backup --quiet --host "${HOST}" --tag "${tag}" --limit-upload "${UPLOAD_KIB_PER_SECOND}" "${directory}"
}

fresh_directory() {
    rm -rf "$1"
    mkdir -p "$1"
}

plain_sql() {
    sudo -n docker run --rm --interactive --network none "${POSTGRES_IMAGE}" pg_restore --file=-
}

services() {
    ssh -o BatchMode=yes "$1" postgres:list | grep --invert-match '^=====>'
}

export_services() {
    local dokku="$1" server="$2" directory="$3" listed service
    listed="$(services "${dokku}")"
    for service in ${listed}; do
        ssh -o BatchMode=yes "${dokku}" postgres:export "${service}" | plain_sql >"${directory}/${server}-${service}.sql"
    done
}

backup_postgres() {
    local directory="${STAGING}/postgres"
    fresh_directory "${directory}"
    export_services "${DOKKU}" main "${directory}"
    export_services "${HOME_LAB_DOKKU}" home-lab "${directory}"
    sudo -n docker exec "${EXPERIMENTS_CONTAINER}" pg_dump --username "${EXPERIMENTS_USER}" --format=custom \
        --no-owner --no-acl "${EXPERIMENTS_DATABASE}" | plain_sql >"${directory}/home-lab-${EXPERIMENTS_DATABASE}.sql"
    restic_backup postgres "${directory}"
}

lake_key() {
    ssh -o BatchMode=yes "${DOKKU}" config:get "${LAKE_READER}" "$1"
}

backup_lake() {
    local directory="${STAGING}/lake"
    local -x RCLONE_CONFIG_LAKE_TYPE=s3 RCLONE_CONFIG_LAKE_PROVIDER=Other RCLONE_CONFIG_LAKE_REGION=garage \
        RCLONE_CONFIG_LAKE_ENDPOINT="${LAKE_ENDPOINT}" RCLONE_CONFIG_LAKE_FORCE_PATH_STYLE=true \
        RCLONE_CONFIG_LAKE_ACCESS_KEY_ID RCLONE_CONFIG_LAKE_SECRET_ACCESS_KEY
    RCLONE_CONFIG_LAKE_ACCESS_KEY_ID="$(lake_key LAKE_ACCESS_KEY_ID)"
    RCLONE_CONFIG_LAKE_SECRET_ACCESS_KEY="$(lake_key LAKE_SECRET_ACCESS_KEY)"
    mkdir -p "${directory}"
    rclone sync "${LAKE_COPY[@]}" "lake:${LAKE_BUCKET}" "${directory}"
    rclone copy "${LAKE_COPY[@]}" --exclude "_delta_log/**" "lake:${LAKE_BUCKET}" "${directory}"
    restic_backup lake "${directory}"
}

backup_bronze() {
    local directory="${STAGING}/bronze" owner
    owner="$(id -u):$(id -g)"
    mkdir -p "${directory}"
    sudo -n rsync --archive --delete --chown="${owner}" "${BRONZE}/" "${directory}/"
    sudo -n rsync --archive --chown="${owner}" --exclude _delta_log "${BRONZE}/" "${directory}/"
    restic_backup bronze "${directory}"
}

backup_videos() {
    local directory="${STAGING}/videos" transient excluded=() login
    for transient in "${TRANSIENT_VIDEOS[@]}"; do
        excluded+=(--exclude "/${transient}/")
    done
    login="$(main_ssh "${VIDEOS_KEY}")"
    mkdir -p "${directory}"
    rsync --archive --delete --delete-excluded "${excluded[@]}" --rsh "${login}" "${MAIN}:./" "${directory}/"
    restic_backup videos "${directory}"
}

main_ssh() {
    [[ -r "$1" ]] || { echo "The read-only key $1 is missing" >&2; return 1; }
    echo "ssh -i $1 -o IdentitiesOnly=yes -o IdentityAgent=none -o BatchMode=yes"
}

backup_vaultwarden() {
    local directory="${STAGING}/vaultwarden" login
    login="$(main_ssh "${VAULTWARDEN_KEY}")"
    fresh_directory "${directory}"
    ${login} "${MAIN}" | tar -x -C "${directory}"
    restic_backup vaultwarden "${directory}"
}

backup_masters() {
    local directory="${STAGING}/masters"
    fresh_directory "${directory}"
    git -C "${SUITE_MIRROR}" archive main "${MASTERS[@]}" | tar -x -C "${directory}"
    restic_backup masters "${directory}"
}

prune() {
    restic forget --quiet --prune --group-by host,tags --limit-upload "${UPLOAD_KIB_PER_SECOND}" "${RETENTION[@]}"
}

next_deadline() {
    local now deadline
    now="$(date -u +%s)"
    deadline="$(date -u -d "today ${DEADLINE}" +%s)"
    ((deadline > now)) || deadline="$(date -u -d "tomorrow ${DEADLINE}" +%s)"
    echo "${deadline}"
}

seconds_left() {
    echo $(($1 - $(date -u +%s)))
}

push() {
    local url="$1" status="$2" message="$3"
    curl --fail --silent --show-error --output /dev/null --max-time 15 --get --data-urlencode "status=${status}" \
        --data-urlencode "msg=${message}" "${url%%\?*}" || log "Uptime Kuma did not take the ${status} push"
}

restore_status() {
    local result
    [[ -f "${RESTORE_RESULT}" ]] || { echo "down no restore test has run yet"; return; }
    result="$(cat "${RESTORE_RESULT}")"
    if [[ "${result}" != ok* ]]; then
        echo "down ${result}"
    elif [[ -n "$(find "${RESTORE_RESULT}" -mtime "+${RESTORE_MAX_DAYS}")" ]]; then
        echo "down the last restore test is older than ${RESTORE_MAX_DAYS} days"
    else
        echo "up ${result}"
    fi
}

run_step() {
    local step="$1" left
    left="$(seconds_left "$2")"
    if ((left <= 0)); then
        log "${step}: no time left before ${DEADLINE} UTC"
        return 1
    fi
    log "${step}: start"
    if ! timeout --signal=INT --kill-after="${STOP_GRACE}" "${left}" "$0" "${step}"; then
        log "${step}: failed"
        return 1
    fi
    log "${step}: done"
}

main() {
    local step failed=() restore deadline
    exec {lock}>"${BACKUP_DIR}/.lock"
    flock --nonblock "${lock}" || exit 0
    source "${MONITORS}"
    # a step the deadline killed leaves its lock behind; plain unlock removes only stale locks, never live ones
    restic unlock || log "restic could not remove the stale locks"
    deadline="$(next_deadline)"
    for step in "${STEPS[@]}"; do
        run_step "${step}" "${deadline}" || failed+=("${step}")
    done
    if [[ "$(date -u +%u)" == "${PRUNE_WEEKDAY}" ]]; then
        run_step prune "${deadline}" || failed+=(prune)
    fi
    restore="$(restore_status)"
    push "${RESTORE_PUSH_URL}" "${restore%% *}" "${restore#* }"
    if ((${#failed[@]} == 0)); then
        push "${BACKUP_PUSH_URL}" up "every backup step finished"
        return
    fi
    log "failed: ${failed[*]}"
    push "${BACKUP_PUSH_URL}" down "failed: ${failed[*]}"
    report_ops "${ALERT}" "${HOST}" "Nightly backup failed" \
        "The nightly backup to Dropbox failed in: ${failed[*]}. See backup.log on the Home Lab." \
        || log "the failure was not reported to Bugsink"
    return 1
}

schedule() {
    source "${MONITORS}"
    [[ -n "${BACKUP_PUSH_URL}" && -n "${RESTORE_PUSH_URL}" ]]
    restic cat config >/dev/null 2>&1 || restic init
    restic snapshots >/dev/null
    (
        crontab -l | grep --invert-match --fixed-strings --regexp="${BACKUP_DIR}/" || (($? == 1))
        echo "${BACKUP_SCHEDULE} timeout ${BACKUP_LIMIT} ${BACKUP_DIR}/backup.sh all >>${BACKUP_DIR}/backup.log 2>&1"
        echo "${RESTORE_SCHEDULE} timeout ${RESTORE_LIMIT} ${BACKUP_DIR}/restore-test.sh all >>${BACKUP_DIR}/restore-test.log 2>&1"
    ) | crontab -
    log "Scheduled: backup '${BACKUP_SCHEDULE}', restore test '${RESTORE_SCHEDULE}' (UTC), logs in ${BACKUP_DIR}"
}

run() {
    case "$1" in
    all) main ;;
    schedule) schedule ;;
    postgres | vaultwarden | lake | videos | masters | bronze) "backup_$1" ;;
    prune) prune ;;
    *) echo "Unknown step $1" >&2 && return 2 ;;
    esac
}

[[ "${BASH_SOURCE[0]}" != "${0}" ]] || run "$1"
