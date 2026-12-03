#!/usr/bin/python3 -I
import fcntl
import json
import os
import re
import subprocess
import sys
import syslog
import time
import tomllib
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

CONFIG = Path("/etc/ops-gate")
TABLE = CONFIG / "verbs.toml"
HOST = CONFIG / "host"
BACKEND_KEY = CONFIG / "backend.pub"
STATE = Path("/var/lib/ops-gate/state.json")
USER = "maintainer-ops"
SUDO = ["/usr/bin/sudo", "--non-interactive", "--"]
PROGRAMS = frozenset(
    {"/usr/bin/df", "/usr/bin/docker", "/usr/bin/dokku", "/usr/bin/du", "/usr/bin/journalctl", "/usr/bin/sha256sum"}
)
REFUSED = 2
TIMED_OUT = 124
LONGEST_COMMAND = 512
WORD = re.compile(r"[A-Za-z0-9._:=@-]+")
INTEGER = re.compile(r"[0-9]{1,6}")
TOKEN = re.compile(r"approval=([0-9]{1,12})\.([0-9a-f]{32})\.([0-9a-f]{128})")
PURPOSE = "retro-speedlab-ops-run"
APPROVAL = "approval="
PLACEHOLDER = re.compile(r"\{(\w+)\}")
LITERAL = re.compile(r"[A-Za-z0-9/._=:@+-]+")
COLOR = re.compile(r"\x1b\[[0-9;]*m")
APP_PATTERN = "[a-z0-9-]+"
SUDOERS_ESCAPED = re.compile(r"([,:=\\])")
REGEX_ESCAPED = re.compile(r"([.+])")
GATE_APPS = ("app", "restartable-app", "guarded-app")
PRIVATE = 0o600

Table = dict[str, Any]
Runner = Callable[[list[str], int], tuple[int, str]]


class Refused(Exception):
    pass


@dataclass(slots=True, frozen=True)
class Call:
    verb: str
    words: tuple[str, ...]
    values: dict[str, str]
    token: str | None


def load_table(path: Path) -> Table:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def allowed_steps(table: Table) -> list[list[str]]:
    steps = [table["apps"]["list"], *(step for entry in table["verbs"].values() for step in entry["steps"])]
    for step in steps:
        if step[0] not in PROGRAMS:
            raise Refused(f"{step[0]} is not a program the ops gate runs")
    return steps


def words_of(command: str) -> list[str]:
    if len(command) > LONGEST_COMMAND:
        raise Refused("the command is too long")
    words = command.split(" ")
    if not all(WORD.fullmatch(word) for word in words):
        raise Refused("a command is plain words separated by single spaces")
    return words


def valid(table: Table, name: str, value: str, apps: Callable[[], set[str]]) -> bool:
    rule = table["arguments"][name]
    match rule["kind"]:
        case "integer":
            return bool(INTEGER.fullmatch(value)) and rule["minimum"] <= int(value) <= rule["maximum"]
        case "choice":
            return value in rule["values"]
        case "app":
            return value in apps()
        case "restartable-app":
            return value in apps() and value not in table["apps"]["never"] + table["apps"]["guarded"]
        case "guarded-app":
            return value in apps() and value in table["apps"]["guarded"]
        case kind:
            raise ValueError(f"The table names an unknown argument kind {kind}")


def checked(table: Table, words: list[str], apps: Callable[[], set[str]]) -> Call:
    verb, given = words[0], words[1:]
    if verb not in table["verbs"]:
        raise Refused(f"{verb} is not a verb of this gate")
    entry = table["verbs"][verb]
    token = given.pop() if given and given[-1].startswith(APPROVAL) else None
    if (entry["class"] == "approval") != (token is not None):
        raise Refused(f"{verb} {'needs' if entry['class'] == 'approval' else 'takes no'} approval")
    if len(given) != len(entry["arguments"]):
        raise Refused(f"{verb} takes {len(entry['arguments'])} arguments")
    for name, value in zip(entry["arguments"], given, strict=True):
        if not valid(table, name, value, apps):
            raise Refused(f"{value} is not a valid {name}")
    return Call(verb, (verb, *given), dict(zip(entry["arguments"], given, strict=True)), token)


def approved_message(host: str, words: tuple[str, ...], expiry: int, nonce: str) -> bytes:
    return "\n".join([PURPOSE, host, *words, str(expiry), nonce]).encode()


def verify(key: bytes, host: str, call: Call, now: int, seconds: int, used: dict[str, int]) -> None:
    found = TOKEN.fullmatch(call.token or "")
    if found is None:
        raise Refused("the approval is malformed")
    expiry, nonce, signature = int(found[1]), found[2], bytes.fromhex(found[3])
    if not now < expiry <= now + seconds:
        raise Refused("the approval has expired or lasts too long")
    try:
        Ed25519PublicKey.from_public_bytes(key).verify(signature, approved_message(host, call.words, expiry, nonce))
    except InvalidSignature as error:
        raise Refused("the backend did not approve this command on this host") from error
    if nonce in used:
        raise Refused("the approval was used already")
    for old in [kept for kept, until in used.items() if until <= now]:
        del used[old]
    used[nonce] = expiry


def limited(table: Table, verb: str, now: int, calls: dict[str, list[int]]) -> None:
    name = table["verbs"][verb]["limit"]
    limit = table["limits"][name]
    recent = [stamp for stamp in calls[name] if stamp > now - limit["seconds"]] if name in calls else []
    if len(recent) >= limit["calls"]:
        raise Refused(f"{name} are limited to {limit['calls']} per {limit['seconds']} seconds on this host")
    calls[name] = [*recent, now]


def replaced(path: Path, content: str) -> None:
    written = path.with_name(f".{path.name}.new")
    written.touch(mode=PRIVATE)
    written.write_text(content, encoding="utf-8")
    written.replace(path)


@contextmanager
def locked(path: Path) -> Iterator[dict[str, Any]]:
    with path.with_suffix(".lock").open("a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = json.loads(path.read_text(encoding="utf-8"))
        yield state
        replaced(path, json.dumps(state))


def rendered(step: list[str], values: dict[str, str]) -> list[str]:
    return [PLACEHOLDER.sub(lambda found: values[found[1]], token) for token in step]


def tail(output: str, characters: int) -> str:
    return output if len(output) <= characters else output[-characters:].partition("\n")[2]


def executed(table: Table, call: Call, run: Runner) -> tuple[int, str]:
    worst, shown = 0, list[str]()
    for step in table["verbs"][call.verb]["steps"]:
        command = rendered(step, call.values)
        code, output = run([*SUDO, *command], table["step_seconds"])
        worst = max(worst, code)
        shown.append(f"$ {' '.join(command)}\n{tail(COLOR.sub('', output), table['output_characters'])}")
    return worst, "\n".join(shown)


def gate(table: Table, host: str, key: bytes, command: str, state: Path, run: Runner) -> tuple[int, str]:
    allowed_steps(table)
    words = words_of(command)
    call = checked(table, words, lambda: host_apps(table, run))
    now = int(time.time())
    with locked(state) as kept:
        if call.token is not None:
            verify(key, host, call, now, table["approval_seconds"], kept["used"])
        limited(table, call.verb, now, kept["calls"])
    return executed(table, call, run)


def host_apps(table: Table, run: Runner) -> set[str]:
    code, output = run([*SUDO, *table["apps"]["list"]], table["step_seconds"])
    if code != 0:
        raise RuntimeError(f"Dokku did not list its apps: {output}")
    return {line.strip() for line in output.splitlines() if line.strip() and not line.startswith("=====>")}


def subprocess_run(command: list[str], seconds: int) -> tuple[int, str]:
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=seconds, check=False)
    except subprocess.TimeoutExpired:
        return TIMED_OUT, f"timed out after {seconds} seconds"
    return done.returncode, done.stdout + done.stderr


def sudoers_token(token: str, table: Table) -> str:
    parts = PLACEHOLDER.split(token)
    for literal in parts[::2]:
        if literal and not LITERAL.fullmatch(literal):
            raise ValueError(f"{token} has characters sudoers cannot match exactly")
    return "".join(
        REGEX_ESCAPED.sub(r"[\1]", part) if index % 2 == 0 else pattern(table, part) for index, part in enumerate(parts)
    )


def pattern(table: Table, name: str) -> str:
    rule = table["arguments"][name]
    if rule["kind"] in GATE_APPS:
        return APP_PATTERN
    if rule["kind"] == "integer":
        return "[0-9]+"
    return "(" + "|".join(REGEX_ESCAPED.sub(r"[\1]", value) for value in rule["values"]) + ")"


def sudoers_line(step: list[str], table: Table) -> str:
    program, arguments = step[0], step[1:]
    if not arguments:
        return f'{USER} ALL=(root) NOPASSWD: {program} ""'
    if any(PLACEHOLDER.search(token) for token in arguments):
        shown = "^" + " ".join(sudoers_token(token, table) for token in arguments) + "$"
    else:
        shown = " ".join(sudoers_token(token, table) for token in arguments)
    return f"{USER} ALL=(root) NOPASSWD: {program} {SUDOERS_ESCAPED.sub(r'\\\1', shown)}"


def sudoers(table: Table) -> str:
    return "\n".join(dict.fromkeys(sudoers_line(step, table) for step in allowed_steps(table))) + "\n"


def refusal(reason: str, command: str) -> int:
    syslog.syslog(syslog.LOG_WARNING, f"refused {command[:LONGEST_COMMAND]!r}: {reason}")
    print(f"refused: {reason}", file=sys.stderr)
    return REFUSED


def serve() -> int:
    syslog.openlog("ops-gate", syslog.LOG_PID, syslog.LOG_AUTH)
    if "SSH_ORIGINAL_COMMAND" not in os.environ:
        return refusal("no command given", "")
    command = os.environ["SSH_ORIGINAL_COMMAND"]
    table, host, key = (
        load_table(TABLE),
        HOST.read_text(encoding="utf-8").strip(),
        bytes.fromhex(BACKEND_KEY.read_text(encoding="utf-8")),
    )
    try:
        code, output = gate(table, host, key, command, STATE, subprocess_run)
    except Refused as refused:
        return refusal(str(refused), command)
    syslog.syslog(syslog.LOG_NOTICE, f"ran {command.split(' approval=')[0]!r}: exit {code}")
    print(output)
    return code


def main(arguments: list[str]) -> int:
    if arguments[:1] == ["--sudoers"] and len(arguments) == 2:
        print(sudoers(load_table(Path(arguments[1]))), end="")
        return 0
    return serve()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
