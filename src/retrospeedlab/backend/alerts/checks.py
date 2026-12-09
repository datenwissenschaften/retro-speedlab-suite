from datetime import date, datetime, timedelta
from statistics import median

from .finding import Finding, finding
from .readings import (
    CiFailure,
    CrashLoop,
    HostReading,
    Monitor,
    OverlayReading,
    QualityFailure,
    Readings,
    RelayReading,
    StreamReading,
    TaskFailure,
)
from .rules import MinutesRule, QualityRule, Rule, Rules, SpikeRule

SECONDS_PER_MINUTE = 60
MINUTES = "min"
OVERLAY = "overlay"
PERCENT = "%"


def minutes_since(moment: datetime, now: datetime) -> float:
    return (now - moment).total_seconds() / SECONDS_PER_MINUTE


def runner_silent(rule: MinutesRule, reported_at: datetime, now: datetime) -> list[Finding]:
    quiet = minutes_since(reported_at, now)
    if quiet <= rule.minutes:
        return []
    cause = f"The runner has not reported for {quiet:.0f} min"
    return [finding("runner_silent", rule, "runner", cause, quiet, MINUTES)]


def stream_lag(rule: MinutesRule, stream: StreamReading | None, now: datetime) -> list[Finding] | None:
    if stream is None:
        return None
    unread = 0.0 if stream.unread_since is None else minutes_since(stream.unread_since, now)
    lag = max(stream.lag_seconds / SECONDS_PER_MINUTE, unread)
    if lag <= rule.minutes:
        return []
    cause = f"Spark streaming is {lag:.0f} min behind the backend's events"
    return [finding("stream_lag", rule, "stream", cause, lag, MINUTES)]


def airflow_failed(rule: Rule, failures: list[TaskFailure]) -> list[Finding]:
    return [
        finding(
            "airflow_failed",
            rule,
            f"{failure.dag}/{failure.task}",
            f"{failure.dag} {failure.task} failed after {failure.tries} tries: {failure.error}",
            failure.tries,
            "tries",
        )
        for failure in failures
    ]


def quality_failed(rule: QualityRule, failures: list[QualityFailure], now: datetime) -> list[Finding]:
    recent = [failure for failure in failures if failure.checked_at >= now - timedelta(hours=rule.hours)]
    newest = {failure.table: failure for failure in sorted(recent, key=lambda failure: failure.checked_at)}
    return [
        finding(
            "quality_failed",
            rule,
            table,
            f"{table} failed {failure.failed} of {failure.checks} quality checks",
            failure.failed,
            "checks",
        )
        for table, failure in newest.items()
    ]


def host_silent(rule: MinutesRule, hosts: list[HostReading], now: datetime) -> list[Finding]:
    quiet = {host.host: minutes_since(host.measured_at, now) for host in hosts}
    return [
        finding("host_silent", rule, host, f"{host} has sent no metrics for {minutes:.0f} min", minutes, MINUTES)
        for host, minutes in quiet.items()
        if minutes > rule.minutes
    ]


def monitor_down(rule: Rule, monitors: list[Monitor] | None) -> list[Finding] | None:
    if monitors is None:
        return None
    return [
        finding(
            "monitor_down",
            rule,
            monitor.name,
            f"Uptime Kuma reports {monitor.name} down, {monitor.uptime_percent:.2f}% up in 24 h",
            monitor.uptime_percent,
            PERCENT,
        )
        for monitor in monitors
        if not monitor.up
    ]


def lab_cost_spike(rule: SpikeRule, days: dict[date, float] | None, today: date) -> list[Finding] | None:
    if days is None or today not in days:
        return None
    before = [today - timedelta(days=back) for back in range(1, rule.days + 1)]
    previous = [days[day] for day in before if day in days]
    if not previous:
        return None
    cost, baseline = days[today], median(previous)
    if len(previous) < rule.days or baseline == 0 or cost < rule.min_usd or cost <= rule.factor * baseline:
        return []
    cause = f"Claude cost today is ${cost:.2f} against a {rule.days}-day median of ${baseline:.2f}"
    return [finding("lab_cost_spike", rule, "tempo", cause, cost, "USD")]


def relay_stopped(rule: MinutesRule, relay: RelayReading, now: datetime) -> list[Finding]:
    unpolled = minutes_since(relay.polled_at, now)
    waited = 0.0 if relay.oldest_waiting_at is None else minutes_since(relay.oldest_waiting_at, now)
    if max(unpolled, waited) <= rule.minutes:
        return []
    if unpolled > waited:
        cause = f"The relay has not asked for the outbox's events for {unpolled:.0f} min"
    else:
        cause = f"{relay.waiting} outbox events have waited {waited:.0f} min for the relay"
    return [finding("relay_stopped", rule, "relay", cause, max(unpolled, waited), MINUTES)]


def stream_offline(rule: MinutesRule, live_at: datetime | None, now: datetime) -> list[Finding] | None:
    if live_at is None:
        return None
    offline = minutes_since(live_at, now)
    if offline <= rule.minutes:
        return []
    cause = f"Twitch has not shown the channel live for {offline:.0f} min"
    return [finding("stream_offline", rule, "twitch", cause, offline, MINUTES)]


def stream_frozen(
    rule: MinutesRule, live: bool, overlays: list[OverlayReading], started: datetime, now: datetime
) -> list[Finding]:
    if not live:
        return []
    on_air = [overlay for overlay in overlays if overlay.on_air]
    heard = [overlay for overlay in on_air if minutes_since(overlay.received_at, now) <= rule.minutes]
    if not heard:
        quiet = minutes_since(max([overlay.received_at for overlay in on_air], default=started), now)
        if quiet <= rule.minutes:
            return []
        cause = f"No on-air stream overlay has sent a heartbeat for {quiet:.0f} min"
        return [finding("stream_frozen", rule, OVERLAY, cause, quiet, MINUTES)]
    stale = min(overlay.stale_seconds for overlay in heard) / SECONDS_PER_MINUTE
    if stale <= rule.minutes:
        return []
    cause = f"The stream overlay's picture or live data has not moved for {stale:.0f} min"
    return [finding("stream_frozen", rule, OVERLAY, cause, stale, MINUTES)]


def stream_reloaded(rule: MinutesRule, overlays: list[OverlayReading], now: datetime) -> list[Finding]:
    reloads = [
        overlay.reload
        for overlay in overlays
        if overlay.reload is not None and minutes_since(overlay.reload.at, now) <= rule.minutes
    ]
    if not reloads:
        return []
    newest = max(reloads, key=lambda reload: reload.at)
    cause = (
        f"The stream overlay reloaded itself because its {newest.reason} froze, {newest.count} times in this session"
    )
    return [finding("stream_reloaded", rule, OVERLAY, cause, newest.count, "reloads")]


def search_crash_loop(rule: MinutesRule, loops: list[CrashLoop], now: datetime) -> list[Finding]:
    return [
        finding(
            "search_crash_loop",
            rule,
            loop.game,
            f"The {loop.game} search stopped {loop.stops} times in one turn, last with exit code {loop.exit_code},"
            " and waits for its next turn",
            loop.stops,
            "stops",
        )
        for loop in loops
        if minutes_since(loop.at, now) <= rule.minutes
    ]


def ci_failed(rule: Rule, failures: list[CiFailure]) -> list[Finding]:
    repositories = sorted({failure.repository for failure in failures})
    return [ci_finding(rule, [failure for failure in failures if failure.repository == name]) for name in repositories]


def ci_finding(rule: Rule, failures: list[CiFailure]) -> Finding:
    jobs = [job for failure in failures for job in failure.jobs]
    runs = "; ".join(
        f"{failure.workflow}: {', '.join(failure.jobs) or 'no job started'} {failure.url}" for failure in failures
    )
    cause = f"CI on main fails in {failures[0].repository}: {runs}"
    return finding("ci_failed", rule, failures[0].repository, cause, len(jobs), "jobs")


def evaluate(rules: Rules, readings: Readings) -> dict[str, list[Finding]]:
    now = readings.now
    results = {
        "runner_silent": runner_silent(rules.runner_silent, readings.search_reported_at, now),
        "stream_lag": stream_lag(rules.stream_lag, readings.stream, now),
        "airflow_failed": airflow_failed(rules.airflow_failed, readings.airflow),
        "quality_failed": quality_failed(rules.quality_failed, readings.quality, now),
        "host_silent": host_silent(rules.host_silent, readings.hosts, now),
        "monitor_down": monitor_down(rules.monitor_down, readings.monitors),
        "lab_cost_spike": lab_cost_spike(rules.lab_cost_spike, readings.lab_costs, now.date()),
        "relay_stopped": relay_stopped(rules.relay_stopped, readings.relay, now),
        "stream_offline": stream_offline(rules.stream_offline, readings.twitch_live_at, now),
        "stream_frozen": stream_frozen(
            rules.stream_frozen,
            minutes_since(readings.runner_reported_at, now) <= rules.stream_frozen.minutes,
            readings.overlays,
            readings.started,
            now,
        ),
        "stream_reloaded": stream_reloaded(rules.stream_reloaded, readings.overlays, now),
        "search_crash_loop": search_crash_loop(rules.search_crash_loop, readings.crash_loops, now),
        "ci_failed": ci_failed(rules.ci_failed, readings.ci),
    }
    return {name: findings for name, findings in results.items() if findings is not None}
