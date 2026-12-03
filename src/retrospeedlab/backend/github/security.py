from dataclasses import dataclass

from ..alerts.finding import Finding, finding
from ..alerts.rules import Rule
from .payload import Payload, repository

OPENED = frozenset({"created", "reopened", "reopened_by_user", "reintroduced", "auto_reopened"})
CLOSED = frozenset({"fixed", "dismissed", "auto_dismissed", "closed_by_user", "resolved"})


def dependabot(alert: Payload) -> str:
    advisory = alert["security_advisory"]
    return f"{advisory['severity']}: {advisory['summary']} in {alert['dependency']['package']['name']}"


def code_scanning(alert: Payload) -> str:
    rule = alert["rule"]
    return f"{rule['security_severity_level'] or rule['severity']}: {rule['description']} by {alert['tool']['name']}"


def secret_scanning(alert: Payload) -> str:
    return f"A {alert['secret_type_display_name']} was pushed"


KINDS = {
    "dependabot_alert": ("Dependabot", dependabot),
    "code_scanning_alert": ("Code scanning", code_scanning),
    "secret_scanning_alert": ("Secret scanning", secret_scanning),
}


@dataclass(frozen=True, slots=True)
class SecurityAlert:
    finding: Finding
    opened: bool


def security_alert(rule: Rule, event: str, payload: Payload) -> SecurityAlert | None:
    if event not in KINDS or payload["action"] not in OPENED | CLOSED:
        return None
    alert, (kind, cause) = payload["alert"], KINDS[event]
    subject = f"{repository(payload)} {kind.lower()} #{alert['number']}"
    text = f"{kind} in {repository(payload)}: {cause(alert)} {alert['html_url']}"
    return SecurityAlert(finding("security_alert", rule, subject, text, 1, "alert"), payload["action"] in OPENED)
