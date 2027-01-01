#!/bin/sh
set -eu

# Dokku's package copies its stock error pages over mine on every update; the apt hook runs this afterwards.
readonly ERRORS=/var/lib/dokku/data/nginx-vhosts/dokku-errors

[ -d "${ERRORS}" ] || exit 0
for page in "$(dirname "$0")"/*-error.html; do
    cmp -s "${page}" "${ERRORS}/$(basename "${page}")" || cp "${page}" "${ERRORS}/"
done
