readonly VAULT="the Default collection of the RetroSpeedLab organization in Vaultwarden"
readonly WIREGUARD=wg0
# Kafka's listener and Tempo's OTLP port for the runner, published only on Kura's WireGuard address
readonly WIREGUARD_KAFKA_PORT=9094
readonly WIREGUARD_OTLP_PORT=4318

# Kura's address on the WireGuard network, the only way Kamado reaches it; pass how a command runs on Kura
kura_wireguard() {
    local address
    address="$("$@" ip -4 -o addr show dev "${WIREGUARD}" | awk '{ sub("/.*", "", $4); print $4 }')"
    [[ -n "${address}" ]] || { echo "Kura has no address on ${WIREGUARD}" >&2; return 1; }
    echo "${address}"
}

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
