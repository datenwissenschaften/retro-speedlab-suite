from dataclasses import dataclass

from .rules import Rule, Severity

Key = tuple[str, str]


@dataclass(frozen=True, slots=True)
class Finding:
    rule: str
    title: str
    subject: str
    severity: Severity
    cause: str
    value: float
    unit: str

    @property
    def key(self) -> Key:
        return self.rule, self.subject


def finding(name: str, rule: Rule, subject: str, cause: str, value: float, unit: str) -> Finding:
    return Finding(name, rule.title, subject, rule.severity, cause, round(value, 2), unit)


def recovered(open_keys: set[Key], evaluated: dict[str, list[Finding]]) -> list[Key]:
    firing = {finding.key for findings in evaluated.values() for finding in findings}
    return sorted(key for key in open_keys if key[0] in evaluated and key not in firing)
