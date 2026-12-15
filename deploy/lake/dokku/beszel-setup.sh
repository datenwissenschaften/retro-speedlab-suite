#!/usr/bin/env bash
set -euo pipefail

# Beszel's hub runs on Main, away from Kura and its Uptime Kuma, so one dead server never silences both.
readonly APP=beszel
readonly DOMAIN=beszel.datenwissenschaften.com
readonly IMAGE=henrygd/beszel:0.18.7
readonly DATA=/var/lib/dokku/data/storage/beszel

source "$(dirname "${BASH_SOURCE[0]}")/apps.sh"

dokku() {
    ssh "${MAIN_DOKKU}" "$@"
}

ensure_app "${MAIN_DOKKU}" "${APP}"
[[ "$(dokku storage:list "${APP}")" == *"${DATA}:/beszel_data"* ]] \
    || dokku storage:mount "${APP}" "${DATA}:/beszel_data"
dokku domains:set "${APP}" "${DOMAIN}"
dokku ports:set "${APP}" http:80:8090 https:443:8090
# the sign-in in front of the hub names the owner in this header, so Beszel asks no password of its own
dokku config:set "${APP}" "APP_URL=https://${DOMAIN}" TRUSTED_AUTH_HEADER=X-Gate-Email
[[ "$(dokku git:report "${APP}" --git-source-image)" == "${IMAGE}" ]] || dokku git:from-image "${APP}" "${IMAGE}"
dokku letsencrypt:active "${APP}" >/dev/null || dokku letsencrypt:enable "${APP}"
echo "Gate it through the sign-in: bash deploy/lake/dokku/gate-setup.sh ${APP}"
