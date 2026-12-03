AS_AGENT: tuple[str, ...] = ("sudo", "--non-interactive", "--user=agent", "--")


def as_agent(command: list[str]) -> list[str]:
    return [*AS_AGENT, *command]
