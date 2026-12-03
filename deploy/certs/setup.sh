#!/usr/bin/env bash
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
readonly HERE
source "${HERE}/../dokku.sh"

readonly MAIN="${MAIN_SERVER:?set MAIN_SERVER, the ssh alias of the Main shell}"
readonly OWNER_EMAIL="${OWNER_EMAIL:?set OWNER_EMAIL, the contact email of the ACME account}"
readonly DOMAINS=(retrospeedlab.com datenwissenschaften.com)
readonly LEGO_VERSION=4.35.2
readonly LEGO_URL="https://github.com/go-acme/lego/releases/download/v${LEGO_VERSION}/lego_v${LEGO_VERSION}_linux_amd64.tar.gz"
# Verify against lego_4.35.2_checksums.txt of the GitHub release before the first run.
readonly LEGO_SHA256=ee5be4bf457de8e3efa86a51651c75c87f0ee0e4e9f3ae14f6034d68365770f3
readonly LIBRARY=/usr/local/lib/wildcard-certs
readonly LEGO_PATH=/etc/wildcard-certs
readonly ZONES=/etc/nsd/zones
readonly ERROR_PAGES=/var/lib/dokku/data/nginx-vhosts/dokku-errors
readonly SITE=/etc/nginx/conf.d/wildcard-404.conf
readonly UNIT=wildcard-certs
readonly PLACEHOLDERS=(
    "LEGO_PATH=${LEGO_PATH}" "OWNER_EMAIL=${OWNER_EMAIL}" "HOOK=${LIBRARY}/nsd-hook.sh"
    "RENEW=${LIBRARY}/renew.sh" "DOMAINS=${DOMAINS[*]}" "ERROR_PAGES=${ERROR_PAGES}"
)

install_file() {
    ssh "${MAIN}" "sudo install -D --owner=root --group=root --mode=$2 /dev/stdin $1"
}

require_file() {
    ssh "${MAIN}" "sudo test -s $1" || {
        echo "Main has no $1" >&2
        exit 1
    }
}

preflight() {
    local domain
    require_file "${ERROR_PAGES}/404-error.html"
    for domain in "${DOMAINS[@]}"; do
        require_file "${ZONES}/${domain}.zone"
    done
}

install_lego() {
    ssh "${MAIN}" sudo --non-interactive bash -s -- "${LEGO_URL}" "${LEGO_SHA256}" "${LEGO_VERSION}" <<'REMOTE'
set -euo pipefail
[[ "$(/usr/local/bin/lego --version 2>/dev/null)" == "lego version $3 "* ]] && exit 0
download="$(mktemp -d)"
trap 'rm -rf "${download}"' EXIT
curl --fail --silent --show-error --location --output "${download}/lego.tar.gz" "$1"
echo "$2  ${download}/lego.tar.gz" | sha256sum --check --quiet
tar --extract --gzip --file="${download}/lego.tar.gz" --directory="${download}" lego
install --owner=root --group=root --mode=0755 "${download}/lego" /usr/local/bin/lego
REMOTE
}

certify() {
    install_file "${LIBRARY}/nsd-hook.sh" 0755 <"${HERE}/nsd-hook.sh"
    install_file "${LIBRARY}/renew.sh" 0755 <"${HERE}/renew.sh"
    templated "${HERE}/${UNIT}.service" "${PLACEHOLDERS[@]}" | install_file "/etc/systemd/system/${UNIT}.service" 0644
    install_file "/etc/systemd/system/${UNIT}.timer" 0644 <"${HERE}/${UNIT}.timer"
    ssh "${MAIN}" "sudo install -d --mode=0700 ${LEGO_PATH} && sudo systemctl daemon-reload"
    ssh "${MAIN}" "sudo systemctl start ${UNIT}.service" || {
        ssh "${MAIN}" "sudo journalctl --unit=${UNIT}.service --lines=40 --no-pager" >&2
        exit 1
    }
    ssh "${MAIN}" "sudo systemctl enable --now --quiet ${UNIT}.timer"
}

site() {
    local domain
    for domain in "${DOMAINS[@]}"; do
        templated "${HERE}/wildcard-404.conf" "DOMAIN=${domain}" "${PLACEHOLDERS[@]}"
    done
}

serve_404() {
    site | install_file "${SITE}.new" 0644
    ssh "${MAIN}" sudo --non-interactive bash -s -- "${SITE}" <<'REMOTE'
set -euo pipefail
site=$1
if cmp --quiet "${site}.new" "${site}"; then
    rm "${site}.new"
    exit 0
fi
previous=false
if [[ -e "${site}" ]]; then
    cp --preserve=all "${site}" "${site}.bak"
    previous=true
fi
mv "${site}.new" "${site}"
if ! nginx -t -q; then
    if [[ "${previous}" == true ]]; then mv "${site}.bak" "${site}"; else rm "${site}"; fi
    echo "nginx rejected ${site}; the previous configuration is back" >&2
    exit 1
fi
systemctl reload nginx
REMOTE
}

preflight
install_lego
certify
serve_404
echo "Unknown subdomains of ${DOMAINS[*]} answer the branded 404; the certificates renew twice a day."
