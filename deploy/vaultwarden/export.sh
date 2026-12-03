#!/usr/bin/env bash
set -euo pipefail

readonly VAULTWARDEN=/opt/vaultwarden/data
readonly KEPT=(attachments sends config.json)

work="$(mktemp --directory)"
trap 'rm -rf "${work}"' EXIT
sqlite3 "${VAULTWARDEN}/db.sqlite3" ".backup '${work}/db.sqlite3'"
cp -a "${VAULTWARDEN}"/rsa_key* "${work}/"
for name in "${KEPT[@]}"; do
    [[ ! -e "${VAULTWARDEN}/${name}" ]] || cp -a "${VAULTWARDEN}/${name}" "${work}/"
done
tar -C "${work}" -cf - .
