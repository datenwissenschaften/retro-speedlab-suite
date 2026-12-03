#!/usr/bin/env bash
set -euo pipefail

readonly SERVER="${RUNNER_SERVER:?set RUNNER_SERVER, the ssh alias of the Home Lab, the GPU server}"
readonly MAIN="${MAIN_SERVER:?set MAIN_SERVER, the ssh alias of the Main shell}"
readonly KEYS="${SPEEDLAB_DIR:?set SPEEDLAB_DIR, the Home Lab folder of the autodeploy, the clones and the maintainer}/backups"
readonly VIDEOS_STORAGE=/var/lib/dokku/data/storage/retro-speedlab-videos
readonly EXPORT=/usr/local/sbin/retro-speedlab-vaultwarden-export

authorize() {
    local comment="$1" command="$2" key
    key="$(ssh "${SERVER}" cat "${KEYS}/$3.key.pub")"
    ssh "${MAIN}" bash -s -- "$(printf '%q ' "${comment}" "${command}" "${key}")" <<'REMOTE'
set -euo pipefail
comment=$1 command=$2 key=$3
keys="${HOME}/.ssh/authorized_keys"
grep --invert-match --fixed-strings "${comment}" "${keys}" > "${keys}.new" || (($? == 1))
printf 'restrict,command="%s" %s\n' "${command}" "${key}" >> "${keys}.new"
chmod 0600 "${keys}.new"
mv "${keys}.new" "${keys}"
REMOTE
}

authorize retro-speedlab-backups-videos "/usr/bin/rrsync -ro ${VIDEOS_STORAGE}" videos
authorize retro-speedlab-backups-vaultwarden "sudo --non-interactive ${EXPORT}" vaultwarden
echo "The Home Lab's backup keys on ${MAIN}: one rsyncs ${VIDEOS_STORAGE} read-only, the other only runs ${EXPORT}."
