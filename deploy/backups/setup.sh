#!/usr/bin/env bash
set -euo pipefail

readonly HERE="$(cd "$(dirname "$0")" && pwd)"
readonly SERVER="${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of the Home Lab, the GPU server}"
readonly RUNNER_DOKKU="${RUNNER_DOKKU:?set RUNNER_DOKKU, the ssh alias of the Home Lab dokku}"
readonly MAIN="${MAIN_SERVER:?set MAIN_SERVER, the ssh alias of the Main shell}"
readonly MAIN_DOKKU=dokku
readonly SPEEDLAB_DIR="${SPEEDLAB_DIR:?set SPEEDLAB_DIR, the Home Lab folder of the autodeploy, the clones and the maintainer}"
readonly FASTDATA_DIR="${FASTDATA_DIR:?set FASTDATA_DIR, the data disk of the Home Lab}"
readonly BACKUP_DIR="${SPEEDLAB_DIR}/backups"
readonly STAGING="${FASTDATA_DIR}/backups/staging"
readonly MAIN_KEYS=(videos vaultwarden)
readonly PACKAGES=(restic rclone rsync jq sqlite3)

source "${HERE}/../dokku.sh"

install_file() {
    install_remote "${SERVER}" "${BACKUP_DIR}/$1" "$2"
}

dokku_target="$(ssh_target "${MAIN_DOKKU}")"
main_target="$(ssh_target "${MAIN}")"
ssh "${SERVER}" sudo --non-interactive env DEBIAN_FRONTEND=noninteractive apt-get install --yes --quiet "${PACKAGES[@]}" >/dev/null
ssh "${SERVER}" "mkdir -p ${BACKUP_DIR} ${STAGING} && chmod 0700 ${BACKUP_DIR}"
backup_script() {
    templated "${HERE}/$1" DOKKU="${dokku_target}" MAIN="${main_target}" RUNNER_DOKKU="${RUNNER_DOKKU}" \
        SPEEDLAB_DIR="${SPEEDLAB_DIR}" FASTDATA_DIR="${FASTDATA_DIR}" | install_file "$1" "$2"
}

for script in backup.sh restore-test.sh; do
    backup_script "${script}" 0755
done
backup_script restic.sh 0644
install_file report.sh 0644 <"${HERE}/../autodeploy/report.sh"
for key in "${MAIN_KEYS[@]}"; do
    ssh "${SERVER}" "test -f ${BACKUP_DIR}/${key}.key || ssh-keygen -q -t ed25519 -N '' -C retro-speedlab-backups-${key} -f ${BACKUP_DIR}/${key}.key"
done
echo "Backups are installed in ${SERVER}:${BACKUP_DIR}; 'backup.sh schedule' there starts them once Dropbox, the restic password and the monitors are set."
