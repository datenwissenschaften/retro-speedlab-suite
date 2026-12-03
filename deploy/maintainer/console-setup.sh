#!/usr/bin/env bash
set -euo pipefail

# steward.retrospeedlab.com: Main holds the name and its certificate, and its nginx carries the console through an
# ssh tunnel that the Home Lab opens, so no port of the Home Lab faces the internet.
readonly APP=retro-speedlab-steward
readonly MAINTAINER=retro-speedlab-maintainer
readonly DOMAIN=steward.retrospeedlab.com
readonly CONSOLE_PORT=8000
readonly TUNNEL_PORT=18195
readonly TUNNEL_USER=steward-tunnel
readonly TUNNEL_HOME=/var/lib/steward-tunnel
readonly SERVICE=retro-speedlab-steward-tunnel
readonly KEYS=/etc/retro-speedlab/steward-tunnel
readonly NGINX_INCLUDE="/home/dokku/${APP}/nginx.conf.d/steward.conf"

source "$(dirname "${BASH_SOURCE[0]}")/../lake/dokku/apps.sh"
readonly FILES="${APPS_SCRIPTS}/../../maintainer/console"
MAIN_ADDRESS="$(ssh -G "${MAIN_SHELL}" | awk '/^hostname /{print $2}')"
readonly MAIN_ADDRESS

step() {
    echo "==> $1"
}

install_on() {
    local host="$1" target="$2" mode="$3" owner="$4"
    ssh "${host}" "staged=\$(mktemp) && cat > \"\${staged}\" && sudo install -D -o ${owner} -g ${owner} -m ${mode} \
        \"\${staged}\" ${target} && rm \"\${staged}\""
}

vhost() {
    step "Main: ${APP} holds ${DOMAIN} and its certificate"
    ensure_app "${MAIN_DOKKU}" "${APP}"
    ssh "${MAIN_DOKKU}" domains:set "${APP}" "${DOMAIN}"
    ssh "${MAIN_DOKKU}" resource:limit --memory 16m --cpu 0.1 "${APP}" >/dev/null
    [[ "$(ssh "${MAIN_DOKKU}" ps:report "${APP}" --deployed)" == true ]] \
        || bash "${APPS_SCRIPTS}/push-dir.sh" "${MAIN_DOKKU}" "${APP}" lan/placeholder
    [[ "$(ssh "${MAIN_DOKKU}" letsencrypt:list)" == *"${APP}"* ]] || ssh "${MAIN_DOKKU}" letsencrypt:enable "${APP}"
}

tunnel_user() {
    local public_key="$1"
    step "Main: ${TUNNEL_USER} may only listen on 127.0.0.1:${TUNNEL_PORT}"
    ssh "${MAIN_SHELL}" "id ${TUNNEL_USER} >/dev/null 2>&1 \
        || sudo useradd --system --create-home --home-dir ${TUNNEL_HOME} --shell /usr/sbin/nologin ${TUNNEL_USER}"
    echo "restrict,port-forwarding,permitlisten=\"127.0.0.1:${TUNNEL_PORT}\" ${public_key}" \
        | install_on "${MAIN_SHELL}" "${TUNNEL_HOME}/.ssh/authorized_keys" 644 root
}

tunnel() {
    step "Home Lab: the tunnel to Main runs now and after every boot"
    ssh "${HOME_LAB}" "sudo test -f ${KEYS}/id_ed25519 || { sudo install -d -m 700 ${KEYS} \
        && sudo ssh-keygen -q -t ed25519 -N '' -C ${SERVICE}@${HOME_LAB} -f ${KEYS}/id_ed25519; }"
    tunnel_user "$(ssh "${HOME_LAB}" "sudo cat ${KEYS}/id_ed25519.pub")"
    echo "${MAIN_ADDRESS} $(ssh "${MAIN_SHELL}" "cut -d' ' -f1,2 /etc/ssh/ssh_host_ed25519_key.pub")" \
        | install_on "${HOME_LAB}" "${KEYS}/known_hosts" 644 root
    templated "${FILES}/${SERVICE}.service" KEYS="${KEYS}" TUNNEL_PORT="${TUNNEL_PORT}" TUNNEL_USER="${TUNNEL_USER}" \
        MAIN_ADDRESS="${MAIN_ADDRESS}" | install_on "${HOME_LAB}" "/etc/systemd/system/${SERVICE}.service" 644 root
    ssh "${HOME_LAB}" "sudo systemctl daemon-reload && sudo systemctl enable --quiet ${SERVICE} \
        && sudo systemctl restart ${SERVICE}"
}

console_port() {
    step "Home Lab: the maintainer's console answers on 127.0.0.1:${TUNNEL_PORT} only"
    local published="--publish 127.0.0.1:${TUNNEL_PORT}:${CONSOLE_PORT}"
    [[ "$(ssh "${HOME_LAB_DOKKU}" docker-options:report "${MAINTAINER}")" == *"${published}"* ]] \
        || ssh "${HOME_LAB_DOKKU}" docker-options:add --process worker "${MAINTAINER}" deploy "${published}"
}

proxy() {
    step "Main: nginx carries ${DOMAIN} through the tunnel, the event stream unbuffered"
    templated "${FILES}/steward.conf" TUNNEL_PORT="${TUNNEL_PORT}" | install_on "${MAIN_SHELL}" "${NGINX_INCLUDE}" 644 dokku
    ssh "${MAIN_DOKKU}" proxy:build-config "${APP}"
}

vhost
tunnel
console_port
proxy
echo "Rebuild the maintainer once so its console takes the port: ssh ${HOME_LAB_DOKKU} ps:rebuild ${MAINTAINER}"
