#!/usr/bin/env bash
set -euo pipefail

readonly BACKEND=retro-speedlab-backend
readonly LAKE=retro-speedlab-lakehouse
readonly SSO_URL=https://sso.retrospeedlab.com
readonly SSO_DOMAIN=sso.retrospeedlab.com
readonly OWNER_DISCORD_ID="${DISCORD_OWNER_ID:?set DISCORD_OWNER_ID, the Discord user id of the owner}"
readonly GATE=/etc/nginx/gate
readonly SECRETS=/etc/nginx/gate/secrets
readonly OWNER_GATE=/etc/nginx/conf.d/owner-gate.conf
readonly NGINX_RESTART=/etc/systemd/system/nginx.service.d/restart.conf
readonly BUGSINK_GATE=/var/lib/dokku/data/storage/bugs-gate
readonly TOOLS_SHELL="${DATA_SERVER:?set DATA_SERVER, the ssh alias of Kura, the server of Bugsink, Umami and Uptime Kuma}"
readonly TOOLS_DOKKU="${DATA_DOKKU:?set DATA_DOKKU, the ssh alias of the dokku on Kura}"
# These run on Kura, whose gate asks the sign-in on Mado over HTTPS; every other gated app runs on Mado.
readonly TOOLS_APPS=" bugs tracking uptime retro-speedlab-tools retro-speedlab-grafana "
# Owner tools on other machines that use this sign-in through their own nginx gate.
readonly OTHER_OWNER_HOSTS=(finance.datenwissenschaften.com security.datenwissenschaften.com)

source "$(dirname "${BASH_SOURCE[0]}")/apps.sh"
readonly GATE_FILES="${APPS_SCRIPTS}/../gate"

servers_of() {
    if [[ "${TOOLS_APPS}" == *" $1 "* ]]; then
        echo "${TOOLS_SHELL} ${TOOLS_DOKKU}"
    else
        echo "${MAIN_SHELL} ${MAIN_DOKKU}"
    fi
}

install_file() {
    local shell="$1" source="$2" target="$3" owner="$4" mode="$5"
    scp -q "${source}" "${shell}:/tmp/gate-file"
    ssh "${shell}" "sudo install -D -o ${owner} -g ${owner} -m ${mode} /tmp/gate-file ${target} && rm /tmp/gate-file"
}

write_secret() {
    local shell="$1" name="$2"
    ssh "${shell}" "sudo install -d -m 700 ${SECRETS} && sudo sh -c 'umask 077 && cat > ${SECRETS}/${name}.conf'"
}

owner_hosts() {
    local conf app shell dokku
    {
        for conf in "${GATE_FILES}"/apps/*.conf; do
            app="$(basename "${conf}" .conf)"
            read -r shell dokku <<< "$(servers_of "${app}")"
            ssh "${dokku}" domains:report "${app}" --domains-app-vhosts | tr ' ' '\n'
        done
        printf '%s\n' "${OTHER_OWNER_HOSTS[@]}"
    } | paste -sd, -
}

sign_in_host() {
    if [[ "$(ssh "${MAIN_DOKKU}" domains:report "${BACKEND}" --domains-app-vhosts)" != *"${SSO_DOMAIN}"* ]]; then
        ssh "${MAIN_DOKKU}" domains:add "${BACKEND}" "${SSO_DOMAIN}"
        ssh "${MAIN_DOKKU}" letsencrypt:enable "${BACKEND}"
    fi
    require_secret "${MAIN_DOKKU}" "${BACKEND}" SSO_SECRET "the output of openssl rand -hex 32"
    local hosts
    hosts="$(owner_hosts)"
    [[ "$(ssh "${MAIN_DOKKU}" config:get "${BACKEND}" SSO_HOSTS)" == "${hosts}" ]] && return
    ssh "${MAIN_DOKKU}" config:set --no-restart "${BACKEND}" "SSO_URL=${SSO_URL}" \
        "DISCORD_OWNER_ID=${OWNER_DISCORD_ID}" "SSO_HOSTS=${hosts}"
    ssh "${MAIN_DOKKU}" ps:rebuild "${BACKEND}"
}

shared_files() {
    local shell="$1" gate="$2" file
    install_file "${shell}" "${GATE_FILES}/owner-gate.conf" "${OWNER_GATE}" root 644
    install_file "${shell}" "${GATE_FILES}/${gate}" "${GATE}/gate.conf" root 644
    for file in proxy.conf signed-in.conf framed.conf umami-login.html; do
        install_file "${shell}" "${GATE_FILES}/${file}" "${GATE}/${file}" root 644
    done
    install_file "${shell}" "${GATE_FILES}/nginx-restart.conf" "${NGINX_RESTART}" root 644
    ssh "${shell}" "sudo systemctl daemon-reload"
}

secrets_for() {
    local app="$1" shell="$2"
    case "${app}" in
        bugs)
            ssh "${shell}" "sudo docker exec bugs.web.1 bugsink-manage shell -c \
                'from users.models import User; print(User.objects.get(is_superuser=True).username)' | tail -1" \
                | xargs printf 'proxy_set_header X-Gate-User "%s";\n' | write_secret "${shell}" bugs ;;
        beszel)
            # the hub's one user is the owner, so the gate signs everyone it lets through in as them
            ssh "${shell}" "sudo python3 -I -" <<'PY' \
                | xargs printf 'proxy_set_header X-Gate-Email "%s";\n' | write_secret "${shell}" beszel
import sqlite3
hub = sqlite3.connect("file:/var/lib/dokku/data/storage/beszel/data.db?mode=ro", uri=True)
print(hub.execute("select email from users where role = 'admin'").fetchone()[0])
PY
            ;;
        tracking)
            printf "proxy_set_body '{\"username\":\"%s\",\"password\":\"%s\"}';\n" \
                "$(plain_secret "${KURA}" "${LAKE}" UMAMI_USERNAME)" \
                "$(plain_secret "${KURA}" "${LAKE}" UMAMI_PASSWORD)" | write_secret "${shell}" tracking ;;
    esac
}

gate_app() {
    local app="$1" shell="$2" dokku="$3"
    install_file "${shell}" "${GATE_FILES}/apps/${app}.conf" "/home/dokku/${app}/nginx.conf.d/gate.conf" dokku 644
    ssh "${shell}" "sudo rm -f /home/dokku/${app}/nginx.conf.d/registration.conf"
    ssh "${dokku}" proxy:build-config "${app}"
}

trust_gate() {
    local app="$1" shell="$2" dokku="$3"
    case "${app}" in
        bugs)
            install_file "${shell}" "${GATE_FILES}/bugsink/settings.py" "${BUGSINK_GATE}/settings.py" root 644
            install_file "${shell}" "${GATE_FILES}/bugsink/middleware.py" "${BUGSINK_GATE}/middleware.py" root 644
            [[ "$(ssh "${dokku}" storage:list bugs)" == *"${BUGSINK_GATE}:/app/gate"* ]] \
                || ssh "${dokku}" storage:mount bugs "${BUGSINK_GATE}:/app/gate"
            ssh "${dokku}" config:set bugs DJANGO_SETTINGS_MODULE=gate.settings ;;
        uptime)
            scp -q "${GATE_FILES}/uptime-disable-auth.js" "${shell}:/tmp/uptime-disable-auth.js"
            ssh "${shell}" "sudo docker cp /tmp/uptime-disable-auth.js uptime.web.1:/tmp/disable-auth.js \
                && sudo docker exec uptime.web.1 node /tmp/disable-auth.js && rm /tmp/uptime-disable-auth.js"
            ssh "${dokku}" ps:restart uptime ;;
    esac
}

sign_in_host
shared_files "${MAIN_SHELL}" gate.conf
shared_files "${TOOLS_SHELL}" remote-gate.conf
for app in "$@"; do
    [[ -f "${GATE_FILES}/apps/${app}.conf" ]] || { echo "gate/apps has no ${app}.conf" >&2; exit 1; }
    read -r shell dokku <<< "$(servers_of "${app}")"
    # Bugsink starts only with its gate settings mounted, so the gate is trusted before its secret is read.
    trust_gate "${app}" "${shell}" "${dokku}"
    secrets_for "${app}" "${shell}"
    gate_app "${app}" "${shell}" "${dokku}"
    echo "${app} on ${shell} signs in through ${SSO_URL}"
done
