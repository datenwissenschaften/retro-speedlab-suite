readonly VAULT="the Default collection of the RetroSpeedLab organization in Vaultwarden"

ssh_target() {
    ssh -G "$1" | awk '/^user /{user=$2} /^hostname /{host=$2} END{print user "@" host}'
}

install_remote() {
    local server="$1" path="$2" mode="$3"
    ssh "${server}" "cat > ${path}.new && chmod ${mode} ${path}.new && mv ${path}.new ${path}"
}

templated() {
    local file="$1" pair expressions=()
    shift
    for pair in "$@"; do
        expressions+=(-e "s|{{${pair%%=*}}}|${pair#*=}|g")
    done
    sed "${expressions[@]}" "${file}"
}

ensure_app() {
    local host="$1" app="$2"
    ssh "${host}" apps:exists "${app}" >/dev/null 2>&1 || ssh "${host}" apps:create "${app}"
}

vault_step() {
    local item="$1" app="$2" value="$3"
    echo "Store ${value} as the vault item ${item} in ${VAULT}; the secrets sync sets ${item%@*} on ${app} within 15 minutes" >&2
}

require_secret() {
    local host="$1" app="$2" item="$3" value="$4"
    ssh "${host}" config:get "${app}" "${item%@*}" >/dev/null && return
    vault_step "${item}" "${app}" "${value}"
    exit 1
}
