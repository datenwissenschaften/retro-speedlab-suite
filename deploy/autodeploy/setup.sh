#!/usr/bin/env bash
set -euo pipefail

readonly SERVER="${DATA_SERVER:?set DATA_SERVER, the ssh alias of Kura, the data server}"
readonly DATA_DOKKU="${DATA_DOKKU:?set DATA_DOKKU, the ssh alias of the dokku on Kura}"
readonly RUNNER_SERVER="${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of Kamado, the GPU server, as Kura knows it}"
readonly RUNNER_DOKKU="${RUNNER_DOKKU:?set RUNNER_DOKKU, the ssh alias of the dokku on Kamado, as Kura knows it}"
readonly SPEEDLAB_DIR="${SPEEDLAB_DIR:?set SPEEDLAB_DIR, the folder on Kura of the autodeploy, the clones and the maintainer}"
readonly RUNNER_WORKING_DIR="${RUNNER_WORKING_DIR:?set RUNNER_WORKING_DIR, the working folder of the runner on Kamado}"
readonly RUNNER_SIGNALS_DIR="${RUNNER_SIGNALS_DIR:?set RUNNER_SIGNALS_DIR, the copy of the runner signal files on Kura}"
readonly WHEELHOUSE_DIR="${WHEELHOUSE_DIR:?set WHEELHOUSE_DIR, the wheelhouse folder on Kura and Kamado}"
readonly HOME_DIR="${SPEEDLAB_DIR}/autodeploy"
readonly SUITE_REPOSITORY=datenwissenschaften/retro-speedlab-suite
readonly MIRROR="${HOME_DIR}/retro-speedlab-suite.git"
readonly MIRROR_KEY="${HOME_DIR}/retro-speedlab-suite.key"
readonly MIRROR_SSH="ssh -i ${MIRROR_KEY} -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"
SUITE_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
readonly SUITE_DIR
declare -rA MAIN_BUILDS=([retro-speedlab-backend]=backend [retro-speedlab-frontend]=www [retro-speedlab-stream]=stream
    [retro-speedlab-docs]=docs [retro-speedlab-games]=site)
readonly SCHEDULE="*/5 * * * *"
readonly SECRETS_SCHEDULE="2-59/15 * * * *"
readonly SECRETS_LIMIT=30m
readonly SECRETS_DIR="${SPEEDLAB_DIR}/secrets"
readonly BW_VERSION=2026.10.1
readonly BW_ZIP="bw-oss-linux-${BW_VERSION}.zip"
readonly BW_SHA256=53384064abe7555039281bc2e6fe51846368ba60db9b7ba89de183409d7f6738
readonly BW_URL="https://github.com/bitwarden/clients/releases/download/cli-v${BW_VERSION}/${BW_ZIP}"
readonly MAIN_DOKKU=dokku
readonly HERE="$(cd "$(dirname "$0")" && pwd)"

source "${HERE}/../dokku.sh"

ssh "${SERVER}" mkdir -p "${HOME_DIR}/coverage" "${RUNNER_SIGNALS_DIR}"

ssh "${SERVER}" "test -f ${MIRROR_KEY} || ssh-keygen -q -t ed25519 -N '' -C retro-speedlab-suite-autodeploy -f ${MIRROR_KEY}"
if ! ssh "${SERVER}" "test -d ${MIRROR} || GIT_SSH_COMMAND='${MIRROR_SSH}' \
    git clone --quiet --bare git@github.com:${SUITE_REPOSITORY}.git ${MIRROR}"; then
    echo "Add this read-only deploy key to ${SUITE_REPOSITORY}, then run this again:" >&2
    ssh "${SERVER}" cat "${MIRROR_KEY}.pub" >&2
    exit 1
fi
ssh "${SERVER}" "git -C ${MIRROR} config core.sshCommand '${MIRROR_SSH}'"

build_from_the_suite() {
    local host="$1" app="$2" folder="deploy/$3"
    ssh "${host}" builder:set "${app}" selected dockerfile
    ssh "${host}" builder-dockerfile:set "${app}" dockerfile-path "${folder}/Dockerfile"
    [[ ! -f "${SUITE_DIR}/${folder}/app.json" ]] || ssh "${host}" app-json:set "${app}" appjson-path "${folder}/app.json"
    [[ ! -f "${SUITE_DIR}/${folder}/Procfile" ]] || ssh "${host}" ps:set "${app}" procfile-path "${folder}/Procfile"
}

for app in "${!MAIN_BUILDS[@]}"; do
    build_from_the_suite "${MAIN_DOKKU}" "${app}" "${MAIN_BUILDS[${app}]}"
done
build_from_the_suite "${DATA_DOKKU}" retro-speedlab-maintainer maintainer
# the backend image exposes 5000, which Dokku would otherwise publish as the host's port 5000
ssh "${MAIN_DOKKU}" ports:set retro-speedlab-backend http:80:5000 https:443:5000

dokku_target="$(ssh_target "${MAIN_DOKKU}")"
install_script() {
    install_remote "${SERVER}" "${HOME_DIR}/$1" 0755
}

install_script report.sh <"${HERE}/report.sh"
templated "${HERE}/autodeploy.sh" DOKKU="${dokku_target}" DATA_DOKKU="${DATA_DOKKU}" \
    RUNNER_SERVER="${RUNNER_SERVER}" RUNNER_DOKKU="${RUNNER_DOKKU}" RUNNER_WORKING_DIR="${RUNNER_WORKING_DIR}" \
    RUNNER_SIGNALS_DIR="${RUNNER_SIGNALS_DIR}" WHEELHOUSE_DIR="${WHEELHOUSE_DIR}" | install_script autodeploy.sh
install_script secrets.py <"${HERE}/secrets.py"
install_script secrets.yaml <"${HERE}/secrets.yaml"
install_script coverage/Dockerfile <"${HERE}/../coverage/Dockerfile"
install_script coverage/coverage.conf <"${HERE}/../coverage/coverage.conf"
ssh "${SERVER}" "mkdir -p -m 700 ${SECRETS_DIR} && test \"\$(${SECRETS_DIR}/bw --version 2>/dev/null)\" = ${BW_VERSION} \
    || (cd \"\$(mktemp -d)\" && curl --fail --silent --show-error --location --output ${BW_ZIP} ${BW_URL} \
        && echo '${BW_SHA256}  ${BW_ZIP}' | sha256sum --check --quiet && unzip -q ${BW_ZIP} bw \
        && install -m 755 bw ${SECRETS_DIR}/bw)"
ssh "${SERVER}" "(crontab -l 2>/dev/null | grep -v -e autodeploy.sh -e secrets.py -e warmup.sh; \
    echo '${SCHEDULE} ${HOME_DIR}/autodeploy.sh >>${HOME_DIR}/autodeploy.log 2>&1'; \
    echo '${SECRETS_SCHEDULE} timeout ${SECRETS_LIMIT} python3 ${HOME_DIR}/secrets.py --mado ${dokku_target} --kura ${DATA_DOKKU} --kamado ${RUNNER_DOKKU} sync >>${HOME_DIR}/secrets.log 2>&1') | crontab -"
echo "Autodeploy runs every 5 minutes; log: ${SERVER}:${HOME_DIR}/autodeploy.log"
echo "The secrets sync runs every 15 minutes once ${SECRETS_DIR}/sync.env exists; log: ${SERVER}:${HOME_DIR}/secrets.log"
