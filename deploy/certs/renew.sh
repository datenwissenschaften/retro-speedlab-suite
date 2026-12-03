#!/usr/bin/env bash
set -euo pipefail

readonly CERTIFICATES="${LEGO_PATH:?set LEGO_PATH, the folder of the wildcard certificates}/certificates"
readonly RENEW_DAYS=30

certify() {
    local domain="$1"
    if [[ -s "${CERTIFICATES}/_.${domain}.crt" ]]; then
        lego --accept-tos --dns exec --domains "*.${domain}" renew --days "${RENEW_DAYS}"
    else
        lego --accept-tos --dns exec --domains "*.${domain}" run
    fi
}

fingerprint() {
    find "${CERTIFICATES}" -name '*.crt' -exec sha256sum {} +
}

(($# > 0)) || { echo "usage: renew.sh <domain>..." >&2; exit 1; }
mkdir -p "${CERTIFICATES}"
before="$(fingerprint)"
failed=0
for domain in "$@"; do
    certify "${domain}" || failed=1
done
if [[ "$(fingerprint)" != "${before}" ]]; then
    nginx -t -q
    systemctl reload nginx
fi
exit "${failed}"
