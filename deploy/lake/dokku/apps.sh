readonly KURA="${DATA_SERVER:?set DATA_SERVER, the ssh alias of Kura, the data server}"
readonly KURA_DOKKU="${DATA_DOKKU:?set DATA_DOKKU, the ssh alias of the dokku on Kura}"
readonly MAIN_DOKKU=dokku
readonly MAIN_SHELL="${MAIN_SERVER:?set MAIN_SERVER, the ssh alias of the Main shell}"
readonly INTERACTIVE_CPU_SHARES=2048
readonly LAN_DOMAINS=(tools.retrospeedlab.com grafana.retrospeedlab.com)
readonly SECRET_CHARACTERS='^[A-Za-z0-9._~@+-]+$'
APPS_SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly APPS_SCRIPTS
source "${APPS_SCRIPTS}/../../dokku.sh"

ensure_network() {
    ssh "${KURA_DOKKU}" network:exists "$1" >/dev/null 2>&1 || ssh "${KURA_DOKKU}" network:create "$1"
}

ensure_mount() {
    local app="$1" source="$2" target="$3"
    [[ "$(ssh "${KURA_DOKKU}" storage:list "${app}")" == *"${source}:${target}"* ]] \
        || ssh "${KURA_DOKKU}" storage:mount "${app}" "${source}:${target}"
}

kura_app() {
    local app="$1" network="$2" memory="$3" cpu="$4" options="$5"
    ensure_app "${KURA_DOKKU}" "${app}"
    ssh "${KURA_DOKKU}" ps:set "${app}" restart-policy unless-stopped
    ssh "${KURA_DOKKU}" docker-options:clear "${app}" deploy
    ssh "${KURA_DOKKU}" docker-options:add "${app}" deploy "--cpu-shares ${INTERACTIVE_CPU_SHARES} --network-alias ${app} ${options}"
    ssh "${KURA_DOKKU}" resource:limit --memory "${memory}" --cpu "${cpu}" "${app}"
    ssh "${KURA_DOKKU}" network:set "${app}" initial-network "${network}"
    ssh "${KURA_DOKKU}" network:set "${app}" bind-all-interfaces false
    ssh "${KURA_DOKKU}" proxy:disable "${app}"
    ssh "${KURA_DOKKU}" checks:disable "${app}"
}

set_once() {
    local app="$1" name="$2" command="$3"
    ssh "${KURA}" "dokku config:get ${app} ${name} >/dev/null || { value=\$(${command}) && test -n \"\${value}\" \
        && dokku config:set --no-restart ${app} ${name}=\"\${value}\" >/dev/null; }"
}

plain_secret() {
    local host="$1" app="$2" name="$3"
    ssh "${host}" "value=\$(sudo dokku config:get ${app} ${name}) && [[ \"\${value}\" =~ ${SECRET_CHARACTERS} ]] \
        && printf '%s' \"\${value}\"" || { echo "${app} ${name} is missing or has characters nginx would misread" >&2; exit 1; }
}

deploy_image() {
    local app="$1" image="$2"
    if [[ "$(ssh "${KURA_DOKKU}" git:report "${app}" --git-source-image)" == "${image}" ]]; then
        ssh "${KURA_DOKKU}" ps:restart "${app}"
    else
        ssh "${KURA_DOKKU}" git:from-image "${app}" "${image}"
    fi
}
