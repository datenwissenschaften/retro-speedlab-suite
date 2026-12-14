#!/usr/bin/env bash
set -euo pipefail

HOME_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly HOME_DIR
readonly DOKKU="{{DOKKU}}"
readonly DOKKU_SSH="ssh -o BatchMode=yes"
declare -rx DATA_DOKKU="{{DATA_DOKKU}}"
declare -rx RUNNER_SERVER="{{RUNNER_SERVER}}"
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
    [retro-speedlab-maintainer]="${PYTHON} src/retrospeedlab/articles deploy/maintainer"
    [retro-speedlab-ask]="${PYTHON} ${VITE} src/retrospeedlab/ask src/retrospeedlab/lake/ask/transport.py web/ask deploy/ask"
)
readonly MAIN_APPS=(retro-speedlab-backend retro-speedlab-frontend retro-speedlab-stream retro-speedlab-docs
    retro-speedlab-games retro-speedlab-ask)
readonly DOCS_APP="retro-speedlab-docs"
readonly DOCS_NUMBERS_STAMP="${HOME_DIR}/.${DOCS_APP}.numbers"
readonly DOCS_NUMBERS_MINUTES=60
readonly RUNNER_APP="retro-speedlab-runner"
readonly RUNNER_WORKING="{{RUNNER_WORKING_DIR}}"
readonly RUNNER_SIGNALS="{{RUNNER_SIGNALS_DIR}}"
readonly LAB_MARKERS="${RUNNER_SIGNALS}/*/.lab-run"
readonly SIGNALS_LOG="${HOME_DIR}/runner-signals.log"
# what the lakehouse and the maintainer read of the runner's working folder, without its archives and videos
readonly SIGNAL_FILES=(--include='*/' --include='/*/.lab-run' --include='/*/cache/tas/record.msgpack'
    --include='/*/cache/tas/search.log' --include='/*/cache/tas/stuck.json' --include='/*/cache/tas/journal.json'
    --include='/*/cache/tas/levels.msgpack' --include='/*/cache/tas/progress.msgpack' --include='/*/agent/reports/***'
    --include='/*/lab/***' --include='/*/hints.json' --include='/*/knowledge.yaml' --exclude='*')
readonly RUNNER_SSH="ssh -o BatchMode=yes -o ConnectTimeout=10"
readonly RUNNER_STAMP="${HOME_DIR}/.runner-deployed"
readonly RUNNER_EVERY_MINUTES=180
readonly RUNNER_CONFIG="src/retrospeedlab/runner/config.yaml"
readonly RUNNER_DEPLOY_MINUTES=30
readonly LAKEHOUSE_APP="retro-speedlab-lakehouse"
readonly AIRFLOW_CONTAINER="retro-speedlab-lakehouse.airflow.1"
readonly DAGS=(lakehouse_hourly lakehouse_nightly lakehouse_mining)
readonly AIRFLOW_WORKER=" airflow worker -- LocalExecutor: "
readonly AIRFLOW_IDLE=" <idle>$"
readonly DAGS_PAUSED_SECONDS=30
readonly MAINTAINER_APP="retro-speedlab-maintainer"
readonly MAINTAINER_STAMP="${HOME_DIR}/.${MAINTAINER_APP}.deployed"
readonly MAINTAINER_REFUSED="${HOME_DIR}/.${MAINTAINER_APP}.refused"
readonly MAINTAINER_DEPLOY_LOG="${HOME_DIR}/${MAINTAINER_APP}.deploy.log"
readonly MAINTAINER_SESSION_LOCK="${SPEEDLAB_DIR}/maintainer/.lock"
readonly MAINTAINER_LOCK_WAIT_SECONDS=1500
readonly MAINTAINER_CONTAINER="${MAINTAINER_APP}.worker.1"
readonly MAINTAINER_POLLED="Every poll step was answered"
readonly MAINTAINER_UNANSWERED="A poll was not answered"
readonly HEALTH_CHECKS=10
readonly HEALTH_EVERY_SECONDS=30
readonly ROLLBACK_ALERT="maintainer_rollback"
readonly ROLLBACK_TITLE="Maintainer deploy rolled back"
readonly FETCH_ATTEMPTS=3
readonly FETCH_RETRY_SECONDS=20
readonly SUITE_API="https://api.github.com/repos/datenwissenschaften/retro-speedlab-suite"
readonly SUITE_RUNS="${SUITE_API}/actions/runs"
readonly CI_WORKFLOW="CI"
readonly COVERAGE_APP="retro-speedlab-coverage"
readonly READ_TOKEN="GITHUB_TOKEN_READ"
readonly COVERAGE_RUNS="${SUITE_API}/actions/workflows/ci.yml/runs?branch=main&event=push&status=success&per_page=1"
readonly COVERAGE_ARTIFACT="coverage-site"
readonly COVERAGE_BUILD="${HOME_DIR}/coverage"
readonly COVERAGE_STAMP="${HOME_DIR}/.${COVERAGE_APP}.deployed"
CI_STATE=""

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
    run="$(github "${token}" "${COVERAGE_RUNS}" | python3 -c '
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

settled() {
    local name="$1" wanted="$2" seen="${HOME_DIR}/.$1.wanted"
    [[ -f "${seen}" && "$(cat "${seen}")" == "${wanted}" ]] && return 0
    echo "${wanted}" >"${seen}"
    log "${name}: new commits, deploying once they are unchanged at the next check"
    return 1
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

deploy_app() {
    local app="$1" wanted="$2" deployed
    deployed="$(read_stamp "${HOME_DIR}/.${app}.deployed")"
    changed "${app}" "${deployed}" "${wanted}" && ready "${app}" "${wanted}" || return 0
    ship "${app}" "${deployed}" "${wanted}" push "${DOKKU}" "${app}" "${wanted}"
}

turn_ends_soon() {
    local turn_minutes
    turn_minutes="$(git -C "${MIRROR}" show "main:${RUNNER_CONFIG}" | sed -n 's/^turn_minutes: *//p')"
    ((turn_minutes - $(date -u +%s) / 60 % turn_minutes <= RUNNER_DEPLOY_MINUTES))
}

runner_stopped() {
    [[ "$(ssh -o BatchMode=yes "${RUNNER_DOKKU}" ps:report "${RUNNER_APP}" --running 2>/dev/null)" == false ]]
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
        changed "${RUNNER_APP}" "${deployed}" "${wanted}" && ready "${RUNNER_APP}" "${wanted}" \
            && settled "${RUNNER_APP}" "${wanted}" || return 0
        if ! turn_ends_soon; then
            log "${RUNNER_APP}: holding the deploy for the last ${RUNNER_DEPLOY_MINUTES} minutes of the search turn"
            return 0
        fi
    fi
    touch "${RUNNER_STAMP}"
    ship "${RUNNER_APP}" "${deployed}" "${wanted}" from_suite "${wanted}" deploy/runner/deploy.sh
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
    changed "${LAKEHOUSE_APP}" "${deployed}" "${wanted}" && ready "${LAKEHOUSE_APP}" "${wanted}" \
        && settled "${LAKEHOUSE_APP}" "${wanted}" || return 0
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
    ship "${LAKEHOUSE_APP}" "${deployed}" "${wanted}" \
        from_suite "${wanted}" deploy/lake/dokku/deploy.sh "${LAKEHOUSE_APP}"
    resume_dags
}

maintainer_state() {
    sudo -n docker inspect --format '{{.State.Running}} {{.RestartCount}}' "${MAINTAINER_CONTAINER}"
}

maintainer_healthy() {
    local since="$1"
    [[ "$(maintainer_state)" == "true 0" ]] \
        && sudo -n docker logs --since "${since}" "${MAINTAINER_CONTAINER}" 2>&1 \
        | grep --fixed-strings "${MAINTAINER_POLLED}" >/dev/null
}

# read before the rollback replaces the container, so the alert says why the deploy was refused
unhealthy_because() {
    local since="$1" state unanswered
    state="$(maintainer_state 2>&1)"
    unanswered="$(sudo -n docker logs --since "${since}" "${MAINTAINER_CONTAINER}" 2>&1 \
        | awk -v said="${MAINTAINER_UNANSWERED}" 'index($0, said) { last = substr($0, index($0, said)) } END { print last }')"
    echo "Running and restarts: ${state}. Last unanswered poll: ${unanswered:-none}."
}

came_up() {
    local since="$1" check
    for ((check = 0; check < HEALTH_CHECKS; check++)); do
        sleep "${HEALTH_EVERY_SECONDS}"
        maintainer_healthy "${since}" && sleep "${HEALTH_EVERY_SECONDS}" && maintainer_healthy "${since}" && return 0
    done
    return 1
}

push_maintainer() {
    push "${DATA_DOKKU}" "${MAINTAINER_APP}" "$1" >>"${MAINTAINER_DEPLOY_LOG}" 2>&1
}

roll_back() {
    local bad="$1" good="$2" because="$3"
    if [[ -z "${good}" ]]; then
        log "${MAINTAINER_APP}: ${bad:0:7} is unhealthy and no earlier deploy is known to roll back to"
    elif push_maintainer "${good}"; then
        log "${MAINTAINER_APP}: rolled back ${bad:0:7} to ${good:0:7}"
    else
        log "${MAINTAINER_APP}: rollback of ${bad:0:7} to ${good:0:7} failed, see ${MAINTAINER_APP}.deploy.log"
    fi
    report_ops "${ROLLBACK_ALERT}" "${MAINTAINER_APP}" "${ROLLBACK_TITLE}" \
        "The maintainer deploy of ${bad} was not healthy within $((HEALTH_CHECKS * HEALTH_EVERY_SECONDS / 60)) minutes, so the autodeploy rolled it back to ${good:-nothing} and deploys the maintainer again once its folders change. ${because}" \
        || log "${MAINTAINER_APP}: the rollback was not reported to Bugsink"
}

ship_maintainer() {
    local wanted="$1" deployed="$2" since
    since="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    log "${MAINTAINER_APP}: deploying ${wanted:0:7} (deployed ${deployed:0:7})"
    if ! push_maintainer "${wanted}"; then
        log "${MAINTAINER_APP}: deploy of ${wanted:0:7} failed, see ${MAINTAINER_APP}.deploy.log"
        return
    fi
    if came_up "${since}"; then
        echo "${wanted}" >"${MAINTAINER_STAMP}"
        log "${MAINTAINER_APP}: ${wanted:0:7} deployed and healthy"
        return
    fi
    echo "${wanted}" >"${MAINTAINER_REFUSED}"
    roll_back "${wanted}" "${deployed}" "$(unhealthy_because "${since}")"
}

deploy_maintainer() {
    local wanted="$1" deployed refused session
    deployed="$(read_stamp "${MAINTAINER_STAMP}")"
    refused="$(read_stamp "${MAINTAINER_REFUSED}")"
    changed "${MAINTAINER_APP}" "${deployed}" "${wanted}" || return 0
    [[ -n "${refused}" ]] && ! changed "${MAINTAINER_APP}" "${refused}" "${wanted}" && return 0
    ready "${MAINTAINER_APP}" "${wanted}" || return 0
    exec {session}<"${MAINTAINER_SESSION_LOCK}"
    # waiting keeps a busy queue from starving the deploy: once the lock is ours, no new session starts
    if flock --timeout "${MAINTAINER_LOCK_WAIT_SECONDS}" "${session}"; then
        ship_maintainer "${wanted}" "${deployed}"
    else
        log "${MAINTAINER_APP}: a session is running, deploying ${wanted:0:7} once it ends"
    fi
    exec {session}<&-
}

mirror_signals() {
    rsync --archive --delete --prune-empty-dirs --timeout 60 --chmod=D755,F644 --rsh "${RUNNER_SSH}" \
        "${SIGNAL_FILES[@]}" "${RUNNER_SERVER}:${RUNNER_WORKING}/" "${RUNNER_SIGNALS}/"
}

deploy_suite() {
    local wanted app runner_on=false
    # Kamado, the GPU server, is often switched off: its signals and its runner deploy catch up once it answers
    if mirror_signals >"${SIGNALS_LOG}" 2>&1; then
        runner_on=true
    fi
    fetch "${SUITE}" "${MIRROR}" +main:main || return 0
    wanted="$(git -C "${MIRROR}" rev-parse main)"
    if "${runner_on}"; then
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
