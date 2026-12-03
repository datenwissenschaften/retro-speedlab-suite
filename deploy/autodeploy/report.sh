readonly OPS_APP="retro-speedlab-backend"
readonly OPS_DSN="BUGSINK_ALERTS_DSN"

store_url() {
    local dsn="$1" rest="${1#*@}"
    echo "${dsn%%://*}://${rest%/*}/api/${rest##*/}/store/"
}

report_ops() {
    local dsn
    dsn="$(ssh -o BatchMode=yes "${DOKKU}" config:get "${OPS_APP}" "${OPS_DSN}")"
    report_event "${dsn}" "$@"
}

report_event() {
    local dsn="$1" rule="$2" subject="$3" title="$4" cause="$5" key="${1#*://}"
    jq --null-input --arg cause "${cause}" --arg id "$(cat /proc/sys/kernel/random/uuid)" \
        --arg at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" --arg rule "${rule}" --arg subject "${subject}" --arg title "${title}" \
        '{event_id: ($id | gsub("-"; "")), timestamp: $at, platform: "other", level: "error",
          transaction: "\($rule):\($subject)", fingerprint: [$rule, $subject], tags: {rule: $rule, subject: $subject},
          exception: {values: [{type: $title, value: $cause}]}}' \
        | curl --fail --silent --show-error --output /dev/null --max-time 15 --data @- \
            --header "Content-Type: application/json" \
            --header "X-Sentry-Auth: Sentry sentry_version=7, sentry_key=${key%%@*}" "$(store_url "${dsn}")"
}
