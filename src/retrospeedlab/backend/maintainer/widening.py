from ops_gate.table import Table

# a larger value lets an approval last longer, a step run longer or say more
CEILINGS = ("approval_seconds", "output_characters", "step_seconds")
# the only part of a verb that does not change what it runs
WORDING = "about"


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


def shown_verb(verb: str, entry: Table) -> str:
    steps = "; ".join(" ".join(step) for step in entry["steps"])
    return f"{verb} ({entry['class']}, limit {entry['limit']}, arguments {entry['arguments']}, runs `{steps}`)"


# what the new table lets the maintainer do that the last signed one did not; empty when it widens nothing
def widenings(before: Table, after: Table) -> list[str]:
    ceilings = [f"{name} {after[name]} (was {before[name]})" for name in CEILINGS if higher(before[name], after[name])]
    limits = [
        f"limit {name} {rule['calls']} calls in {rule['seconds']} s (was {old['calls']} in {old['seconds']} s)"
        for name, rule in after["limits"].items()
        if name in before["limits"] and looser_limit(old := before["limits"][name], rule)
    ]
    arguments = [
        f"argument {name} {rule} (was {old})"
        for name, rule in after["arguments"].items()
        if name in before["arguments"] and looser_argument(old := before["arguments"][name], rule)
    ]
    verbs = [
        f"{'changed' if verb in before['verbs'] else 'new'} verb {shown_verb(verb, entry)}"
        for verb, entry in after["verbs"].items()
        if verb not in before["verbs"] or runs(before["verbs"][verb]) != runs(entry)
    ]
    return ceilings + limits + arguments + verbs
