readonly APP=vault
readonly HOST="{{VAULT_HOST}}"
readonly DATA=/opt/vaultwarden/data
readonly STATE=/var/lib/vaultwarden-ops
readonly EXPORT=/usr/local/sbin/retro-speedlab-vaultwarden-export
readonly JAIL=vaultwarden

alert() {
    local dsn
    dsn="$(<"${STATE}/dsn")"
    report_event "${dsn}" "$1" "${HOST}" "$2" "$3"
}
