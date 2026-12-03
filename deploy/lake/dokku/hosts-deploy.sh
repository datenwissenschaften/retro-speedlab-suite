#!/usr/bin/env bash
set -euo pipefail

DOKKU_SCRIPTS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly DOKKU_SCRIPTS

bash "${DOKKU_SCRIPTS}/push-dir.sh" dokku retro-speedlab-hosts hosts
bash "${DOKKU_SCRIPTS}/push-dir.sh" "${RUNNER_DOKKU:?set RUNNER_DOKKU, the ssh alias of the Home Lab dokku}" retro-speedlab-hosts hosts
