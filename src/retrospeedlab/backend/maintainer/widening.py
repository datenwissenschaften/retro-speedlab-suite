from dataclasses import dataclass

from ops_gate.table import Table

# a larger value lets an approval last longer, a step run longer or say more
CEILINGS = ("approval_seconds", "output_characters", "step_seconds")
# the only part of a verb that does not change what it runs
WORDING = "about"
NEW, CHANGED, LOOSER = "New", "Changed", "Looser"


# the gate compares and slices with these numbers, where nan, zero, a negative or a float lifts the limit instead
def higher(before: int, after: object) -> bool:
    return not (type(after) is int and 0 < after <= before)


def lower(before: int, after: object) -> bool:
    return not (type(after) is int and after >= before)


def looser_limit(before: Table, after: Table) -> bool:
    return higher(before["calls"], after["calls"]) or lower(before["seconds"], after["seconds"])


def looser_argument(before: Table, after: Table) -> bool:
    if after["kind"] != before["kind"]:
        return True
    if after["kind"] == "integer":
        return lower(before["minimum"], after["minimum"]) or not (
            type(after["maximum"]) is int and after["maximum"] <= before["maximum"]
        )
    if after["kind"] == "choice":
        return not set(after["values"]) <= set(before["values"])
    # the app kinds pick from the table's apps, which the backend's reach fixes
    return False


def runs(entry: Table) -> Table:
    return {key: value for key, value in entry.items() if key != WORDING}


# one thing the new table lets the maintainer do that the last signed one did not; a new verb says what it does
@dataclass(slots=True, frozen=True)
class Widened:
    kind: str
    name: str
    about: str | None


def new_verb(verb: str, entry: Table) -> Widened:
    return Widened(NEW, verb, entry[WORDING])


# what the new table widens, verbs first; empty when it widens nothing
def widenings(before: Table, after: Table) -> list[Widened]:
    verbs = [
        Widened(CHANGED, verb, None) if verb in before["verbs"] else new_verb(verb, entry)
        for verb, entry in after["verbs"].items()
        if verb not in before["verbs"] or runs(before["verbs"][verb]) != runs(entry)
    ]
    limits = [
        Widened(LOOSER, f"{name} limit", None)
        for name, rule in after["limits"].items()
        if name in before["limits"] and looser_limit(before["limits"][name], rule)
    ]
    arguments = [
        Widened(LOOSER, name, None)
        for name, rule in after["arguments"].items()
        if name in before["arguments"] and looser_argument(before["arguments"][name], rule)
    ]
    ceilings = [Widened(LOOSER, name, None) for name in CEILINGS if higher(before[name], after[name])]
    return verbs + limits + arguments + ceilings


# the names of each kind, in the order they widen
def by_kind(wider: list[Widened]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for widened in wider:
        found.setdefault(widened.kind, []).append(widened.name)
    return found
