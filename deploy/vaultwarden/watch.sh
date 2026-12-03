#!/usr/bin/env bash
set -euo pipefail

source "$(dirname "${BASH_SOURCE[0]}")/report.sh"
source "$(dirname "${BASH_SOURCE[0]}")/vaultwarden.sh"

readonly SINCE="${STATE}/since"
readonly PUSH_URL="${STATE}/push-url"
readonly FAIL2BAN_LOG=/var/log/fail2ban.log
readonly FAILED_LOGIN='\]\[ERROR\] (Username or password is incorrect|Username or access code is incorrect|Invalid admin token|Invalid TOTP code)'
readonly ADMIN_LOGIN='\(post_admin_login\) POST /admin/.* => (200|303) '

vaultwarden_log() {
    journalctl --quiet --identifier "${JAIL}" --since "@$1" --until "@$2" --output cat
}

banned() {
    awk -v since="$(date -u -d "@$1" '+%F %T')" -v until="$(date -u -d "@$2" '+%F %T')" -v ban="[${JAIL}] Ban " \
        '{ at = $1 " " substr($2, 1, 8) } at >= since && at < until && index($0, ban) { print $NF }' "${FAIL2BAN_LOG}"
}

new_devices() {
    sqlite3 -readonly "${DATA}/db.sqlite3" "select devices.name || ' (type ' || devices.atype || ') of ' || users.email
        from devices join users on users.uuid = devices.user_uuid
        where devices.created_at >= datetime($1, 'unixepoch') and devices.created_at < datetime($2, 'unixepoch')"
}

heartbeat() {
    local url
    url="$(<"${PUSH_URL}")"
    curl --fail --silent --show-error --output /dev/null --max-time 15 --get --data-urlencode "status=$1" \
        --data-urlencode "msg=$2" "${url%%\?*}"
}

finish() {
    local status=$?
    if ((status == 0)); then
        heartbeat up "watched"
    else
        heartbeat down "watch.sh failed with exit code ${status}, see journalctl -t vaultwarden-watch"
    fi
}

count() {
    grep --count --extended-regexp "$1" <<<"$2" || (($? == 1))
}

main() {
    local since until log failed admin bans devices
    since="$(<"${SINCE}")"
    until="$(date -u +%s)"
    [[ "${since}" =~ ^[0-9]+$ ]] || { echo "${SINCE} holds no timestamp" >&2; return 1; }
    log="$(vaultwarden_log "${since}" "${until}")"
    failed="$(count "${FAILED_LOGIN}" "${log}")"
    admin="$(count "${ADMIN_LOGIN}" "${log}")"
    bans="$(banned "${since}" "${until}" | paste -sd ' ')"
    devices="$(new_devices "${since}" "${until}" | paste -sd ';' | sed 's/;/; /g')"
    ((admin == 0)) || alert vaultwarden_admin_login "Vaultwarden admin login" \
        "${admin} sign-in(s) to the admin page since $(date -u -d "@${since}" '+%F %R') UTC"
    ((failed == 0)) && [[ -z "${bans}" ]] || alert vaultwarden_failed_logins "Vaultwarden failed logins" \
        "${failed} failed login(s) since $(date -u -d "@${since}" '+%F %R') UTC; banned for an hour: ${bans:-nobody}"
    [[ -z "${devices}" ]] || alert vaultwarden_new_device "Vaultwarden new device login" "${devices}"
    echo "${until}" >"${SINCE}"
}

if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    trap finish EXIT
    main
fi
