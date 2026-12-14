#!/usr/bin/env bash
set -euo pipefail

readonly SECONDARY_ADDRESS="${1:?pass the address of the secondary nameserver}"
readonly CONFIG=/etc/nsd/nsd.conf
readonly KEY=/etc/nsd/transfer.key
readonly PATTERN=/etc/nsd/nsd.conf.d/secondary.conf
readonly REWRITE=/usr/local/lib/dns/zones-to-secondary.awk
readonly BACKUP="${CONFIG}.before-secondary"

[[ -s "${KEY}" ]] || (umask 077 && openssl rand -base64 32 >"${KEY}")
install -D --mode=0640 /dev/stdin "${PATTERN}" <<EOF
key:
    name: "transfer"
    algorithm: hmac-sha256
    secret: "$(<"${KEY}")"

pattern:
    name: "to-secondary"
    notify: ${SECONDARY_ADDRESS} transfer
    provide-xfr: ${SECONDARY_ADDRESS} transfer
EOF
chgrp nsd "${PATTERN}"
[[ -e "${BACKUP}" ]] || cp --preserve=all "${CONFIG}" "${BACKUP}"
rewritten="$(mktemp)"
trap 'rm -f "${rewritten}"' EXIT
awk -f "${REWRITE}" "${CONFIG}" >"${rewritten}"
nsd-checkconf "${rewritten}"
if ! cmp --quiet "${rewritten}" "${CONFIG}"; then
    install --mode=0644 "${rewritten}" "${CONFIG}"
    systemctl restart nsd
fi
systemctl is-active --quiet nsd
echo "Primary: every zone notifies and transfers to the secondary."
