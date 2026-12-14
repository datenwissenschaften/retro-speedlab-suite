#!/usr/bin/env bash
set -euo pipefail

DOKKU_SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly DOKKU_SCRIPTS

bash "${DOKKU_SCRIPTS}/push-dir.sh" dokku retro-speedlab-hosts hosts
bash "${DOKKU_SCRIPTS}/push-dir.sh" "${DATA_DOKKU:?set DATA_DOKKU, the ssh alias of the dokku on Kura}" retro-speedlab-hosts hosts
