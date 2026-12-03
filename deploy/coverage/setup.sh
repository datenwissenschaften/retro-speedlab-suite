#!/usr/bin/env bash
set -euo pipefail

readonly HOST=dokku
readonly APP=retro-speedlab-coverage
readonly DOMAIN=coverage.datenwissenschaften.com
readonly TOKEN=GITHUB_TOKEN_READ

source "$(dirname "${BASH_SOURCE[0]}")/../dokku.sh"

ensure_app "${HOST}" "${APP}"
ssh "${HOST}" domains:set "${APP}" "${DOMAIN}"
ssh "${HOST}" resource:limit --memory 64m --cpu 0.25 "${APP}"
require_secret "${HOST}" "${APP}" "${TOKEN}" "a fine-grained GitHub token with read-only access to public repositories"
echo "The autodeploy pushes the first coverage site after the next green CI run on main, then: ssh ${HOST} letsencrypt:enable ${APP}"
