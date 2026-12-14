#!/usr/bin/env bash
set -euo pipefail

exec bash "$(dirname "${BASH_SOURCE[0]}")/push-dir.sh" "${DATA_DOKKU:?set DATA_DOKKU, the ssh alias of the dokku on Kura}" retro-speedlab-lake lake
