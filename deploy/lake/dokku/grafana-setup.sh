#!/usr/bin/env bash
set -euo pipefail

readonly TEMPO=retro-speedlab-tempo
readonly TEMPO_IMAGE=grafana/tempo:2.10.11@sha256:e9b87299373f864bcab2ec24e7c65a02569128587f7db375fd2f6d7a0cd2a745
readonly POSTGRES=retro-speedlab-experiments-postgres
readonly POSTGRES_IMAGE=postgres:16.16-alpine@sha256:e7642ac3e515e24afb33f63eb6a21f3326e4c0ae6110129f5ef206ee48502c93
readonly GRAFANA=retro-speedlab-grafana
readonly GRAFANA_IMAGE=grafana/grafana:13.3.4@sha256:c6919b5b2ffb5faddc76c9080460a7048ae24b88978458248756841e510121b5
readonly GRAFANA_DOMAIN=grafana.retrospeedlab.com
readonly GRAFANA_URL="https://${GRAFANA_DOMAIN}/"
readonly FASTDATA="${FASTDATA_DIR:?set FASTDATA_DIR, the data disk of Kura}"
readonly TEMPO_DATA="${FASTDATA}/tempo"
readonly GRAFANA_DATA="${FASTDATA}/grafana"
readonly POSTGRES_DATA="${FASTDATA}/experiments"
readonly TEMPO_USER=10001
readonly GRAFANA_USER=472
readonly TRACES_NETWORK=retro-speedlab-traces
readonly LAKEHOUSE=retro-speedlab-lakehouse
readonly LAKEHOUSE_NETWORK=retro-speedlab-lakehouse
readonly CONFIG="$(dirname "${BASH_SOURCE[0]}")/../grafana"
readonly DATABASE=experiments
readonly WRITER=lakehouse
readonly READY_TRIES=60

source "$(dirname "${BASH_SOURCE[0]}")/apps.sh"

dokku() {
    ssh "${KURA_DOKKU}" "$@"
}

copy_config() {
    ssh "${KURA}" "sudo -n install -d -m 700 -o ${TEMPO_USER} -g ${TEMPO_USER} ${TEMPO_DATA} ${TEMPO_DATA}/data \
        && sudo -n install -d -m 700 -o ${GRAFANA_USER} -g ${GRAFANA_USER} ${GRAFANA_DATA} ${GRAFANA_DATA}/data \
        && sudo -n install -d -m 700 ${POSTGRES_DATA} ${POSTGRES_DATA}/postgres \
        && sudo -n rm -rf ${TEMPO_DATA}/config ${GRAFANA_DATA}/config"
    ssh "${KURA}" "sudo -n install -d ${TEMPO_DATA}/config && sudo -n tee ${TEMPO_DATA}/config/tempo.yaml >/dev/null" \
        <"${CONFIG}/tempo.yaml"
    tar -C "${CONFIG}" -c provisioning dashboards \
        | ssh "${KURA}" "sudo -n install -d ${GRAFANA_DATA}/config && sudo -n tar -C ${GRAFANA_DATA}/config -x --no-same-owner"
}

create_reader() {
    ssh "${KURA}" "for try in \$(seq ${READY_TRIES}); do \
        sudo -n docker exec ${POSTGRES}.web.1 pg_isready -q -U ${WRITER} && break; sleep 5; done; \
        { printf '\\set password %s\n' \"\$(dokku config:get ${GRAFANA} EXPERIMENTS_READER_PASSWORD)\"; cat; } \
        | sudo -n docker exec -i ${POSTGRES}.web.1 psql -q -v ON_ERROR_STOP=1 -U ${WRITER} -d ${DATABASE}" \
        <"${CONFIG}/reader.sql"
}

copy_config
ensure_network "${TRACES_NETWORK}"
ensure_network "${LAKEHOUSE_NETWORK}"

# the runner on Kamado sends its lab traces over WireGuard; wireguard-setup.sh keeps every other way to that address closed
kura="$(kura_wireguard ssh "${KURA}")"
kura_app "${TEMPO}" "${TRACES_NETWORK}" 384m 0.5 "--publish ${kura}:${WIREGUARD_OTLP_PORT}:${WIREGUARD_OTLP_PORT}"
ensure_mount "${TEMPO}" "${TEMPO_DATA}/config" /etc/tempo
ensure_mount "${TEMPO}" "${TEMPO_DATA}/data" /var/tempo
dokku config:set --no-restart "${TEMPO}" GOMEMLIMIT=320MiB >/dev/null
dokku ps:set -- "${TEMPO}" dockerfile-start-cmd -config.file=/etc/tempo/tempo.yaml
deploy_image "${TEMPO}" "${TEMPO_IMAGE}"

kura_app "${POSTGRES}" "${LAKEHOUSE_NETWORK}" 256m 0.5 ""
ensure_mount "${POSTGRES}" "${POSTGRES_DATA}/postgres" /var/lib/postgresql/data
dokku config:set --no-restart "${POSTGRES}" POSTGRES_USER="${WRITER}" POSTGRES_DB="${DATABASE}" >/dev/null
set_once "${POSTGRES}" POSTGRES_PASSWORD "openssl rand -hex 24"
deploy_image "${POSTGRES}" "${POSTGRES_IMAGE}"

kura_app "${GRAFANA}" "${LAKEHOUSE_NETWORK}" 384m 0.5 ""
# the owner reaches Grafana on its own name, behind the sign-in that gate-setup.sh adds
dokku proxy:enable "${GRAFANA}"
dokku domains:set "${GRAFANA}" "${GRAFANA_DOMAIN}"
dokku ports:set "${GRAFANA}" http:80:3000
ensure_mount "${GRAFANA}" "${GRAFANA_DATA}/data" /var/lib/grafana
ensure_mount "${GRAFANA}" "${GRAFANA_DATA}/config/provisioning" /etc/grafana/provisioning
ensure_mount "${GRAFANA}" "${GRAFANA_DATA}/config/dashboards" /etc/grafana/dashboards
dokku network:set "${GRAFANA}" attach-post-deploy "${TRACES_NETWORK}"
dokku config:set --no-restart "${GRAFANA}" GF_SERVER_ROOT_URL="${GRAFANA_URL}" GF_SECURITY_ALLOW_EMBEDDING=true \
    GF_SECURITY_COOKIE_SECURE=true GF_SECURITY_COOKIE_SAMESITE=lax GF_SECURITY_DISABLE_GRAVATAR=true \
    GF_AUTH_ANONYMOUS_ENABLED=true GF_AUTH_ANONYMOUS_ORG_ROLE=Viewer GF_USERS_VIEWERS_CAN_EDIT=true \
    GF_USERS_ALLOW_SIGN_UP=false GF_ANALYTICS_REPORTING_ENABLED=false GF_ANALYTICS_CHECK_FOR_UPDATES=false \
    GF_ANALYTICS_CHECK_FOR_PLUGIN_UPDATES=false GF_NEWS_NEWS_FEED_ENABLED=false GF_PLUGINS_PREINSTALL_DISABLED=true \
    GF_DASHBOARDS_DEFAULT_HOME_DASHBOARD_PATH=/etc/grafana/dashboards/experiments.json GF_LOG_LEVEL=warn \
    GOMEMLIMIT=320MiB >/dev/null
set_once "${GRAFANA}" GF_SECURITY_ADMIN_PASSWORD "openssl rand -hex 16"
set_once "${GRAFANA}" EXPERIMENTS_READER_PASSWORD "openssl rand -hex 24"
deploy_image "${GRAFANA}" "${GRAFANA_IMAGE}"
create_reader
set_once "${LAKEHOUSE}" EXPERIMENTS_DATABASE_PASSWORD "dokku config:get ${POSTGRES} POSTGRES_PASSWORD"
