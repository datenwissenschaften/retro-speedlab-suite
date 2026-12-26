#!/usr/bin/env bash
set -euo pipefail

readonly SERVER="${DATA_SERVER:?set DATA_SERVER, the ssh alias of Kura, the data server}"

source "$(dirname "${BASH_SOURCE[0]}")/../../dokku.sh"

# Docker publishes past ufw, so this keeps Kura's WireGuard address to wg0 and Kura itself, now and at every wg0 start
kura="$(kura_wireguard ssh "${SERVER}")"
ssh "${SERVER}" sudo -n bash -s "${WIREGUARD}" "${kura}" <<'GUARD'
set -euo pipefail
interface="$1" address="$2" config="/etc/wireguard/$1.conf"
drop="PREROUTING ! -i ${interface} -d ${address} -j DROP"
local_traffic="PREROUTING -i lo -d ${address} -j ACCEPT"
for rule in "${drop}" "${local_traffic}"; do
    read -r -a words <<<"${rule}"
    iptables -t raw -C "${words[@]}" 2>/dev/null || iptables -t raw -I "${words[@]}"
done
hooked="${drop/${interface}/%i}"
if ! grep -qF -- "${hooked}" "${config}"; then
    sed -i -e "/^\[Interface\]/a PostUp = iptables -t raw -I ${hooked}; iptables -t raw -I ${local_traffic}" \
        -e "/^\[Interface\]/a PreDown = iptables -t raw -D ${local_traffic}; iptables -t raw -D ${hooked}" "${config}"
fi
echo "Only ${interface} and Kura itself reach Kura's WireGuard address"
GUARD
