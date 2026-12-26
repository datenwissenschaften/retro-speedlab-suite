#!/usr/bin/env bash
set -euo pipefail

HOME_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly HOME_DIR
readonly DOKKU="{{DOKKU}}"
readonly DOKKU_SSH="ssh -o BatchMode=yes"
declare -rx DATA_DOKKU="{{DATA_DOKKU}}"
declare -rx RUNNER_DOKKU="{{RUNNER_DOKKU}}"
declare -rx WHEELHOUSE_DIR="{{WHEELHOUSE_DIR}}"
readonly SPEEDLAB_DIR="${HOME_DIR%/*}"
readonly SUITE="retro-speedlab-suite"
readonly MIRROR="${HOME_DIR}/${SUITE}.git"
readonly PYTHON="pyproject.toml uv.lock :(glob)src/retrospeedlab/*.py"
readonly GAMES="${PYTHON} src/retrospeedlab/engine src/retrospeedlab/games"
readonly SEARCH="${GAMES} src/retrospeedlab/search"
readonly VITE="web/package.json web/package-lock.json web/liveApi.js web/pressKit.js web/tsconfig.json web/vite.config.js web/shared"
readonly DOCS="${PYTHON} src/retrospeedlab/docs_site src/retrospeedlab/engine src/retrospeedlab/games/collection.yaml"
declare -rA FOLDERS=(
    [retro-speedlab-runner]="${SEARCH} src/retrospeedlab/runner deploy/runner"
    [retro-speedlab-backend]="${GAMES} src/retrospeedlab/backend deploy/backend"
    [retro-speedlab-frontend]="${VITE} web/gamePages.js src/retrospeedlab/games/collection.yaml web/site web/branding deploy/www"
    [retro-speedlab-stream]="${VITE} web/gamePages.js src/retrospeedlab/games/collection.yaml web/stream web/ask deploy/stream"
    [retro-speedlab-docs]="${DOCS} docs-site deploy/docs"
    [retro-speedlab-games]="${GAMES} src/retrospeedlab/arcade deploy/site"
    [retro-speedlab-lakehouse]="${SEARCH} src/retrospeedlab/lake deploy/lake docs-site/pages"
    [retro-speedlab-maintainer]="${PYTHON} src/retrospeedlab/articles src/retrospeedlab/backend/discord/owner.py src/retrospeedlab/backend/discord/post.py deploy/maintainer"
    [retro-speedlab-ask]="${PYTHON} ${VITE} src/retrospeedlab/ask src/retrospeedlab/lake/ask/transport.py web/ask deploy/ask"
)
readonly MAIN_APPS=(retro-speedlab-backend retro-speedlab-frontend retro-speedlab-stream retro-speedlab-docs
    retro-speedlab-games retro-speedlab-ask)
readonly DOCS_APP="retro-speedlab-docs"
readonly DOCS_NUMBERS_STAMP="${HOME_DIR}/.${DOCS_APP}.numbers"
readonly DOCS_NUMBERS_MINUTES=60
readonly RUNNER_APP="retro-speedlab-runner"
readonly RUNNER_SIGNALS="{{RUNNER_SIGNALS_DIR}}"
readonly LAB_MARKERS="${RUNNER_SIGNALS}/*/.lab-run"
readonly SIGNALS_LOG="${HOME_DIR}/runner-signals.log"
# what the lakehouse and the maintainer read of the runner's working folder, without its archives and videos;
# Dokku splits the command on spaces and drops backslashes, hence [.]
readonly SIGNAL_FILES='working/[^/]+/([.]lab-run|hints[.]json|knowledge[.]yaml|cache/tas/(record|levels|progress)[.]msgpack|cache/tas/(search[.]log|stuck[.]json|journal[.]json)|agent/reports/.+|lab/.+)'
readonly RUNNER_SSH=(ssh -o BatchMode=yes -o ConnectTimeout=10)
readonly RUNNER_STAMP="${HOME_DIR}/.runner-deployed"
readonly RUNNER_EVERY_MINUTES=180
readonly RUNNER_CONFIG="src/retrospeedlab/runner/config.yaml"
readonly RUNNER_DEPLOY_MINUTES=30
readonly WHEELHOUSE_INPUTS=(uv.lock deploy/lake/jars.lock deploy/lake/java.lock deploy/runner/Dockerfile
    deploy/wheelhouse.sh)
readonly WHEELHOUSE_STAMP="${HOME_DIR}/.wheelhouse.filled"
readonly WHEELHOUSE_LOG="${HOME_DIR}/wheelhouse.log"
readonly LAKEHOUSE_APP="retro-speedlab-lakehouse"
readonly AIRFLOW_CONTAINER="retro-speedlab-lakehouse.airflow.1"
readonly DAGS=(lakehouse_hourly lakehouse_nightly lakehouse_mining)
readonly AIRFLOW_WORKER=" airflow worker -- LocalExecutor: "
readonly AIRFLOW_IDLE=" <idle>$"
readonly DAGS_PAUSED_SECONDS=30
readonly MAINTAINER_APP="retro-speedlab-maintainer"
readonly MAINTAINER_SESSION_LOCK="${SPEEDLAB_DIR}/maintainer/.lock"
readonly MAINTAINER_LOCK_WAIT_SECONDS=1500
readonly MAINTAINER_CONTAINER="${MAINTAINER_APP}.worker.1"
readonly MAINTAINER_POLLED="Every poll step was answered"
readonly MAINTAINER_UNANSWERED="A poll was not answered"
readonly HEALTH_CHECKS=10
readonly HEALTH_EVERY_SECONDS=30
readonly HEALTH_URL_SECONDS=10
declare -rA HEALTH_URLS=(
    [retro-speedlab-backend]=https://api.retrospeedlab.com/games
    [retro-speedlab-frontend]=https://www.retrospeedlab.com
    [retro-speedlab-stream]=https://stream.retrospeedlab.com
    [retro-speedlab-docs]=https://docs.retrospeedlab.com
    [retro-speedlab-games]=https://games.retrospeedlab.com
    [retro-speedlab-ask]=https://ask.retrospeedlab.com/health
    # the owner gate answers Kura with a 403, so only the lakehouse's containers tell its health
    [retro-speedlab-lakehouse]=""
    # the maintainer serves nothing, so its containers and its log tell its health
    [retro-speedlab-maintainer]=""
)
readonly ROLLBACK_ALERT="deploy_rollback"
readonly ROLLBACK_TITLE="Deploy rolled back"
readonly FETCH_ATTEMPTS=3
readonly FETCH_RETRY_SECONDS=20
readonly SUITE_API="https://api.github.com/repos/datenwissenschaften/retro-speedlab-suite"
readonly SUITE_RUNS="${SUITE_API}/actions/runs"
readonly CI_WORKFLOW="CI"
readonly COVERAGE_APP="retro-speedlab-coverage"
readonly READ_TOKEN="GITHUB_TOKEN_READ"
readonly PASSED_RUNS="${SUITE_API}/actions/workflows/ci.yml/runs?branch=main&event=push&status=success&per_page=1"
readonly COVERAGE_ARTIFACT="coverage-site"
readonly COVERAGE_BUILD="${HOME_DIR}/coverage"
readonly COVERAGE_STAMP="${HOME_DIR}/.${COVERAGE_APP}.deployed"
CI_STATE=""
# cron's PATH lacks the uv that setup.sh installs for the wheelhouse
export PATH="${HOME}/.local/bin:${PATH}"

source "${HOME_DIR}/report.sh"

log() {
    echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*"
}

fetch() {
    local name="$1" directory="$2" refspec="$3" attempt failure
    for ((attempt = 1; attempt <= FETCH_ATTEMPTS; attempt++)); do
        failure="$(git -C "${directory}" fetch --quiet origin "${refspec}" 2>&1)" && return 0
        log "${name}: fetch ${attempt} of ${FETCH_ATTEMPTS} from GitHub failed: ${failure//$'\n'/ }"
        ((attempt == FETCH_ATTEMPTS)) || sleep "${FETCH_RETRY_SECONDS}"
    done
    log "${name}: skipped until the next run"
    return 1
}

github() {
    curl --fail --silent --show-error --location --max-time 120 --header @- "${@:2}" <<<"Authorization: Bearer $1"
}

on_dokku() {
    ssh -o BatchMode=yes "${DOKKU}" "$@"
}

read_token() {
    on_dokku config:get "${COVERAGE_APP}" "${READ_TOKEN}"
}

read_stamp() {
    [[ ! -f "$1" ]] || cat "$1"
}

ci_passed() {
    github "$1" "${SUITE_RUNS}?head_sha=$2&event=push" | python3 -c '
import json, sys
runs = [run for run in json.load(sys.stdin)["workflow_runs"] if run["name"] == sys.argv[1]]
sys.exit(0 if runs and runs[0]["conclusion"] == "success" else 1)' "${CI_WORKFLOW}"
}

newest_passed() {
    github "$1" "${PASSED_RUNS}" | python3 -c '
import json, sys
print(*(run["head_sha"] for run in json.load(sys.stdin)["workflow_runs"]))'
}

ready() {
    local app="$1" wanted="$2" token
    if [[ -z "${CI_STATE}" ]]; then
        CI_STATE=waiting
        token="$(read_token)" && ci_passed "${token}" "${wanted}" && CI_STATE=passed
    fi
    [[ "${CI_STATE}" == passed ]] && return 0
    log "${app}: ${wanted:0:7} waits for a passed ${CI_WORKFLOW} run"
    return 1
}

changed() {
    local app="$1" deployed="$2" wanted="$3" folders
    read -r -a folders <<<"${FOLDERS[${app}]}"
    [[ -z "${deployed}" ]] || ! git -C "${MIRROR}" diff --quiet "${deployed}" "${wanted}" -- "${folders[@]}" 2>/dev/null
}

latest_coverage() {
    local token="$1" run
    run="$(github "${token}" "${PASSED_RUNS}" | python3 -c '
import json, sys
print(*(run["id"] for run in json.load(sys.stdin)["workflow_runs"]))')" || return
    [[ -n "${run}" ]] || return 0
    github "${token}" "${SUITE_RUNS}/${run}/artifacts?name=${COVERAGE_ARTIFACT}" | python3 -c '
import json, sys
print(*(artifact["id"] for artifact in json.load(sys.stdin)["artifacts"] if not artifact["expired"]))'
}

publish_coverage() {
    local token="$1" artifact="$2" site="$3"
    github "${token}" "${SUITE_API}/actions/artifacts/${artifact}/zip" --output "${site}/site.zip" \
        && unzip -q "${site}/site.zip" -d "${site}/site" && rm "${site}/site.zip" \
        && cp "${COVERAGE_BUILD}/Dockerfile" "${COVERAGE_BUILD}/coverage.conf" "${site}/" \
        && git -C "${site}" init --quiet --initial-branch=main && git -C "${site}" add --all \
        && git -C "${site}" -c user.name=RetroSpeedLab -c user.email=noreply@retrospeedlab.com \
            commit --quiet --message "${COVERAGE_ARTIFACT} ${artifact}" \
        && git -C "${site}" -c core.sshCommand="${DOKKU_SSH}" push --quiet --force "${DOKKU}:${COVERAGE_APP}" main:main
}

deploy_coverage() {
    local token artifact deployed site
    if ! token="$(read_token)"; then
        log "${COVERAGE_APP}: ${READ_TOKEN} could not be read, skipped until the next run"
        return 0
    fi
    if ! artifact="$(latest_coverage "${token}")"; then
        log "${COVERAGE_APP}: GitHub did not answer, skipped until the next run"
        return 0
    fi
    deployed="$(read_stamp "${COVERAGE_STAMP}")"
    [[ -z "${artifact}" || "${artifact}" == "${deployed}" ]] && return
    log "${COVERAGE_APP}: deploying ${COVERAGE_ARTIFACT} ${artifact} (deployed ${deployed:-none})"
    site="$(mktemp -d)"
    if publish_coverage "${token}" "${artifact}" "${site}" >>"${HOME_DIR}/${COVERAGE_APP}.deploy.log" 2>&1; then
        echo "${artifact}" >"${COVERAGE_STAMP}"
        log "${COVERAGE_APP}: ${COVERAGE_ARTIFACT} ${artifact} deployed"
    else
        log "${COVERAGE_APP}: deploy of ${COVERAGE_ARTIFACT} ${artifact} failed, see ${COVERAGE_APP}.deploy.log"
    fi
    rm -rf "${site}"
}

push() {
    git -C "${MIRROR}" -c core.sshCommand="${DOKKU_SSH}" push --quiet --force "$1:$2" "$3:refs/heads/main"
}

from_suite() {
    local commit="$1" script="$2" tree status=0
    tree="$(mktemp -d)"
    git clone --quiet --shared --no-checkout "${MIRROR}" "${tree}" \
        && git -C "${tree}" checkout --quiet --detach "${commit}" \
        && DATA_SERVER="$(hostname)" bash "${tree}/${script}" "${@:3}" || status=$?
    rm -rf "${tree}"
    return "${status}"
}

ship() {
    local app="$1" deployed="$2" wanted="$3"
    log "${app}: deploying ${wanted:0:7} (deployed ${deployed:0:7})"
    if "${@:4}" >>"${HOME_DIR}/${app}.deploy.log" 2>&1; then
        echo "${wanted}" >"${HOME_DIR}/.${app}.deployed"
        log "${app}: ${wanted:0:7} deployed"
    else
        log "${app}: deploy of ${wanted:0:7} failed, see ${app}.deploy.log"
    fi
}

# a refused commit stays refused until the app's folders change again
due() {
    local app="$1" deployed="$2" wanted="$3" refused
    refused="$(read_stamp "${HOME_DIR}/.${app}.refused")"
    changed "${app}" "${deployed}" "${wanted}" || return 1
    [[ -z "${refused}" ]] || changed "${app}" "${refused}" "${wanted}" || return 1
    ready "${app}" "${wanted}"
}

dokku_of() {
    case "$1" in
    "${LAKEHOUSE_APP}" | "${MAINTAINER_APP}") echo "${DATA_DOKKU}" ;;
    *) echo "${DOKKU}" ;;
    esac
}

deploy_commit() {
    local app="$1" commit="$2"
    case "${app}" in
    "${LAKEHOUSE_APP}") from_suite "${commit}" deploy/lake/dokku/deploy.sh "${app}" ;;
    *) push "$(dokku_of "${app}")" "${app}" "${commit}" ;;
    esac >>"${HOME_DIR}/${app}.deploy.log" 2>&1
}

containers() {
    ssh -o BatchMode=yes "$(dokku_of "$1")" ps:inspect "$1"
}

containers_running() {
    containers "$1" | python3 -c '
import json, sys
found = json.load(sys.stdin)
sys.exit(0 if found and all(each["State"]["Running"] and each["RestartCount"] == 0 for each in found) else 1)'
}

containers_said() {
    containers "$1" | python3 -c '
import json, sys
print("; ".join("%s running %s, restarts %s" % (each["Name"], json.dumps(each["State"]["Running"]), each["RestartCount"])
    for each in json.load(sys.stdin)))'
}

answers() {
    [[ -n "$1" ]] && curl --fail --silent --output /dev/null --max-time "${HEALTH_URL_SECONDS}" "$1"
}

polled() {
    sudo -n docker logs --since "$1" "${MAINTAINER_CONTAINER}" 2>&1 | grep --fixed-strings "${MAINTAINER_POLLED}" >/dev/null
}

healthy() {
    local app="$1" since="$2" answered="$3"
    containers_running "${app}" \
        && { ! "${answered}" || answers "${HEALTH_URLS[${app}]}"; } \
        && { [[ "${app}" != "${MAINTAINER_APP}" ]] || polled "${since}"; }
}

# read before the rollback replaces the containers, so the alert says why the deploy was refused
unhealthy_because() {
    local app="$1" since="$2" answered="$3" url="${HEALTH_URLS[$1]}" unanswered
    echo -n "Containers: $(containers_said "${app}" 2>&1)."
    ! "${answered}" || answers "${url}" || echo -n " ${url} no longer answers."
    [[ "${app}" == "${MAINTAINER_APP}" ]] || return 0
    unanswered="$(sudo -n docker logs --since "${since}" "${MAINTAINER_CONTAINER}" 2>&1 \
        | awk -v said="${MAINTAINER_UNANSWERED}" 'index($0, said) { last = substr($0, index($0, said)) } END { print last }')"
    echo -n " Last unanswered poll: ${unanswered:-none}."
}

came_up() {
    local check
    for ((check = 0; check < HEALTH_CHECKS; check++)); do
        sleep "${HEALTH_EVERY_SECONDS}"
        healthy "$@" && sleep "${HEALTH_EVERY_SECONDS}" && healthy "$@" && return 0
    done
    return 1
}

roll_back() {
    local app="$1" bad="$2" good="$3" because="$4"
    if [[ -z "${good}" ]]; then
        log "${app}: ${bad:0:7} is unhealthy and no earlier deploy is known to roll back to"
    elif deploy_commit "${app}" "${good}"; then
        log "${app}: rolled back ${bad:0:7} to ${good:0:7}"
    else
        log "${app}: rollback of ${bad:0:7} to ${good:0:7} failed, see ${app}.deploy.log"
    fi
    report_ops "${ROLLBACK_ALERT}" "${app}" "${ROLLBACK_TITLE}" \
        "The ${app} deploy of ${bad} was not healthy within $((HEALTH_CHECKS * HEALTH_EVERY_SECONDS / 60)) minutes, so the autodeploy rolled it back to ${good:-nothing} and deploys ${app} again once its folders change. ${because}" \
        || log "${app}: the rollback was not reported to Bugsink"
}

# the app's health URL counts only when it answered before the deploy
ship_checked() {
    local app="$1" deployed="$2" wanted="$3" since answered=false
    since="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    ! answers "${HEALTH_URLS[${app}]}" || answered=true
    log "${app}: deploying ${wanted:0:7} (deployed ${deployed:0:7})"
    if ! deploy_commit "${app}" "${wanted}"; then
        log "${app}: deploy of ${wanted:0:7} failed, see ${app}.deploy.log"
        return
    fi
    if came_up "${app}" "${since}" "${answered}"; then
        echo "${wanted}" >"${HOME_DIR}/.${app}.deployed"
        log "${app}: ${wanted:0:7} deployed and healthy"
        return
    fi
    echo "${wanted}" >"${HOME_DIR}/.${app}.refused"
    roll_back "${app}" "${wanted}" "${deployed}" "$(unhealthy_because "${app}" "${since}" "${answered}")"
}

deploy_app() {
    local app="$1" wanted="$2" deployed
    deployed="$(read_stamp "${HOME_DIR}/.${app}.deployed")"
    due "${app}" "${deployed}" "${wanted}" || return 0
    ship_checked "${app}" "${deployed}" "${wanted}"
}

turn_ends_soon() {
    local turn_minutes
    turn_minutes="$(git -C "${MIRROR}" show "main:${RUNNER_CONFIG}" | sed -n 's/^turn_minutes: *//p')"
    ((turn_minutes - $(date -u +%s) / 60 % turn_minutes <= RUNNER_DEPLOY_MINUTES))
}

runner_stopped() {
    [[ "$("${RUNNER_SSH[@]}" "${RUNNER_DOKKU}" ps:report "${RUNNER_APP}" --running 2>/dev/null)" == false ]]
}

deploy_runner() {
    local wanted="$1" deployed
    compgen -G "${LAB_MARKERS}" >/dev/null && return 0
    [[ -n "$(find "${RUNNER_STAMP}" -mmin "-${RUNNER_EVERY_MINUTES}" 2>/dev/null)" ]] && return 0
    deployed="$(read_stamp "${HOME_DIR}/.${RUNNER_APP}.deployed")"
    # a runner without a process searches nothing, so there is no turn to wait for
    if runner_stopped; then
        ready "${RUNNER_APP}" "${wanted}" || return 0
        log "${RUNNER_APP}: not running, deploying ${wanted:0:7} now"
    else
        changed "${RUNNER_APP}" "${deployed}" "${wanted}" && ready "${RUNNER_APP}" "${wanted}" || return 0
        if ! turn_ends_soon; then
            log "${RUNNER_APP}: holding the deploy for the last ${RUNNER_DEPLOY_MINUTES} minutes of the search turn"
            return 0
        fi
    fi
    touch "${RUNNER_STAMP}"
    ship "${RUNNER_APP}" "${deployed}" "${wanted}" from_suite "${wanted}" deploy/runner/deploy.sh
}

# the runner builds offline, so the wheelhouse first gets what the wanted commit pins; it only ever adds files
refresh_wheelhouse() {
    local wanted="$1" inputs
    if ! inputs="$(git -C "${MIRROR}" rev-parse "${WHEELHOUSE_INPUTS[@]/#/${wanted}:}")"; then
        log "wheelhouse: the pins of ${wanted:0:7} could not be read; the runner waits"
        return 1
    fi
    [[ "${inputs}" != "$(read_stamp "${WHEELHOUSE_STAMP}")" ]] || return 0
    if ! from_suite "${wanted}" deploy/wheelhouse.sh >>"${WHEELHOUSE_LOG}" 2>&1; then
        log "wheelhouse: filling for ${wanted:0:7} failed, see wheelhouse.log; the runner waits"
        return 1
    fi
    echo "${inputs}" >"${WHEELHOUSE_STAMP}"
    log "wheelhouse: filled for ${wanted:0:7}, see wheelhouse.log"
}

airflow_task_running() {
    awk -v worker="${AIRFLOW_WORKER}" -v idle="${AIRFLOW_IDLE}" \
        '$0 ~ worker && $0 !~ idle { busy = 1 } END { exit !busy }' <<<"$1"
}

resume_dags() {
    set_dags unpause || log "${LAKEHOUSE_APP}: the DAGs could not all be unpaused"
}

set_dags() {
    local verb="$1" dag set=0
    for dag in "${DAGS[@]}"; do
        if ! sudo -n docker exec "${AIRFLOW_CONTAINER}" airflow dags "${verb}" "${dag}" >/dev/null 2>&1; then
            log "${LAKEHOUSE_APP}: airflow dags ${verb} ${dag} failed"
            set=1
        fi
    done
    return "${set}"
}

deploy_lakehouse() {
    local wanted="$1" deployed processes
    deployed="$(read_stamp "${HOME_DIR}/.${LAKEHOUSE_APP}.deployed")"
    due "${LAKEHOUSE_APP}" "${deployed}" "${wanted}" || return 0
    if ! set_dags pause; then
        resume_dags
        return 0
    fi
    sleep "${DAGS_PAUSED_SECONDS}"
    if ! processes="$(sudo -n docker top "${AIRFLOW_CONTAINER}" -eo pid,args)"; then
        log "${LAKEHOUSE_APP}: Airflow's processes could not be read, deploying ${wanted:0:7} at the next run"
        resume_dags
        return 0
    fi
    if airflow_task_running "${processes}"; then
        log "${LAKEHOUSE_APP}: DAGs paused, deploying ${wanted:0:7} once the running task ends"
        return 0
    fi
    ship_checked "${LAKEHOUSE_APP}" "${deployed}" "${wanted}"
    resume_dags
}

deploy_maintainer() {
    local wanted="$1" deployed session
    deployed="$(read_stamp "${HOME_DIR}/.${MAINTAINER_APP}.deployed")"
    due "${MAINTAINER_APP}" "${deployed}" "${wanted}" || return 0
    exec {session}<"${MAINTAINER_SESSION_LOCK}"
    # waiting keeps a busy queue from starving the deploy: once the lock is ours, no new session starts
    if flock --timeout "${MAINTAINER_LOCK_WAIT_SECONDS}" "${session}"; then
        ship_checked "${MAINTAINER_APP}" "${deployed}" "${wanted}"
    else
        log "${MAINTAINER_APP}: a session is running, deploying ${wanted:0:7} once it ends"
    fi
    exec {session}<&-
}

# Kura has only Dokku on Kamado: the files stream out of the runner's container, or a one-off one while it is stopped
mirror_signals() {
    local container=(enter "${RUNNER_APP}" web) copy status=0
    ! runner_stopped || container=(run "${RUNNER_APP}")
    copy="$(mktemp -d)"
    "${RUNNER_SSH[@]}" "${RUNNER_DOKKU}" "${container[@]}" find working -regextype posix-extended -regex "${SIGNAL_FILES}" \
        -type f -exec tar --create --file=- --ignore-failed-read --warning=no-file-changed '{}' + >"${copy}/signals.tar" \
        || status=$?
    # tar exits 1 when a file grew while it was read, as the search log does; only an archive tells that from a failure
    if ((status == 0)) || { ((status == 1)) && [[ -s "${copy}/signals.tar" ]]; }; then
        status=0
        { [[ ! -s "${copy}/signals.tar" ]] || tar --extract --ignore-zeros --file="${copy}/signals.tar" -C "${copy}"; } \
            && mkdir -p "${copy}/working" \
            && rsync --archive --delete --chmod=D755,F644 "${copy}/working/" "${RUNNER_SIGNALS}/" || status=$?
    fi
    rm -rf "${copy}"
    return "${status}"
}

deploy_suite() {
    local wanted app token runner_on=false
    # Kamado, the GPU server, is often switched off: its signals and its runner deploy catch up once it answers
    if mirror_signals >"${SIGNALS_LOG}" 2>&1; then
        runner_on=true
    fi
    fetch "${SUITE}" "${MIRROR}" +main:main || return 0
    # not main itself: while merges come faster than CI runs, main never has a passed run
    token="$(read_token)" && wanted="$(newest_passed "${token}")" || return 0
    if [[ -z "${wanted}" ]] || ! git -C "${MIRROR}" merge-base --is-ancestor "${wanted}" main; then
        log "${SUITE}: no commit on main has a passed ${CI_WORKFLOW} run yet"
        return 0
    fi
    # the lake's Java and Spark jars come from the wheelhouse too, so it fills even while Kamado is off
    if refresh_wheelhouse "${wanted}" && "${runner_on}"; then
        deploy_runner "${wanted}"
    fi
    for app in "${MAIN_APPS[@]}"; do
        deploy_app "${app}" "${wanted}"
    done
    deploy_lakehouse "${wanted}"
    deploy_maintainer "${wanted}"
}

rebuild_docs() {
    on_dokku docker-options:clear "${DOCS_APP}" build \
        && on_dokku docker-options:add "${DOCS_APP}" build "--build-arg NUMBERS_HOUR=$(date -u +%Y-%m-%dT%H)" \
        && on_dokku ps:rebuild "${DOCS_APP}"
}

refresh_docs() {
    local fresh
    fresh="$(find "${DOCS_NUMBERS_STAMP}" "${HOME_DIR}/.${DOCS_APP}.deployed" -mmin "-${DOCS_NUMBERS_MINUTES}" \
        2>/dev/null)" || true
    [[ -z "${fresh}" ]] || return 0
    touch "${DOCS_NUMBERS_STAMP}"
    if rebuild_docs >>"${HOME_DIR}/${DOCS_APP}.deploy.log" 2>&1; then
        log "${DOCS_APP}: rebuilt with the hourly numbers"
    else
        log "${DOCS_APP}: the hourly rebuild failed, see ${DOCS_APP}.deploy.log"
    fi
}

main() {
    exec {lock}>"${HOME_DIR}/.lock"
    flock --nonblock "${lock}" || exit 0
    deploy_suite
    deploy_coverage
    refresh_docs
}

[[ "${BASH_SOURCE[0]}" != "${0}" ]] || main
