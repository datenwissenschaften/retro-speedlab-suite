import argparse
import base64
import fcntl
import json
import logging
import os
import re
import stat
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import yaml

AUTODEPLOY_DIR = Path(__file__).resolve().parent
SECRETS_DIR = AUTODEPLOY_DIR.parent / "secrets"
SECRETS_FILE = AUTODEPLOY_DIR / "secrets.yaml"
AUTODEPLOY_SCRIPT = AUTODEPLOY_DIR / "autodeploy.sh"
AUTODEPLOY_LOCK = AUTODEPLOY_DIR / ".lock"
PENDING_FILE = AUTODEPLOY_DIR / ".secrets.pending"
FAILED_FILE = AUTODEPLOY_DIR / ".secrets.failed"
LOG_FILE = AUTODEPLOY_DIR / "secrets.log"
SYNC_ENV = SECRETS_DIR / "sync.env"
SYNC_BW = SECRETS_DIR / "bw"
SYNC_BW_DATA = SECRETS_DIR / "bw-data"
OWNER_BW = "bw"
DOKKU_SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10"]
ORGANIZATION = "RetroSpeedLab"
COLLECTION = "Default collection"
CREDENTIALS = {"BW_SERVER", "BW_CLIENTID", "BW_CLIENTSECRET", "BW_PASSWORD"}
SECTIONS = {"shared", "per_app", "unsynced"}
HOSTS = frozenset({"mado", "kura", "kamado"})
# Kamado, the GPU server, is often switched off; its secrets wait until it answers again
SOMETIMES_OFF = frozenset({"kamado"})
TARGET_FIELDS = {"host", "app"}
KEY_NAME = re.compile(r"[A-Z][A-Z0-9_]*")
APP_NAME = re.compile(r"retro-speedlab-[a-z0-9-]+")
SECRET_LIKE = re.compile(r"TOKEN|SECRET|PASSWORD|_KEY|DSN|JWT")
PRIVATE_MODE = 0o600
LOGIN = 1
BUSY = 3
REBUILT = frozenset({"retro-speedlab-backend"})
IDLE = {
    "retro-speedlab-runner": ('! compgen -G "${LAB_MARKERS}" >/dev/null', ":"),
    "retro-speedlab-maintainer": (
        '{ exec {session}<"${MAINTAINER_SESSION_LOCK}"; flock --nonblock "${session}"; }',
        ":",
    ),
    "retro-speedlab-lakehouse": (
        '{ set_dags pause || { set_dags unpause; false; }; } && sleep "${DAGS_PAUSED_SECONDS}" && '
        '{ processes="$(sudo -n docker top "${AIRFLOW_CONTAINER}" -eo pid,args)" || { set_dags unpause; false; }; } '
        '&& ! airflow_task_running "${processes}"',
        "set_dags unpause",
    ),
}
ALWAYS_IDLE = (":", ":")
RESTART = (
    'source "$1"; {idle} || exit {busy}; status=0; '
    'ssh -o BatchMode=yes "$2" ps:{verb} "$3" >/dev/null 2>&1 || status=$?; {after}; exit "${{status}}"'
)
REPORT = 'source "$1"; report_ops "${@:2}"'
REPORT_RULE = "secrets_sync"
REPORT_SUBJECT = "secrets-sync"
REPORT_TITLE = "Secrets sync failed"
EXPECTED = (OSError, KeyError, ValueError)

logger = logging.getLogger("secrets-sync")


class SyncError(RuntimeError):
    pass


@dataclass(slots=True, frozen=True, order=True)
class Target:
    host: str
    app: str

    def __str__(self) -> str:
        return f"{self.host}/{self.app}"


@dataclass(slots=True, frozen=True)
class Secret:
    item: str
    key: str
    targets: tuple[Target, ...]


@dataclass(slots=True, frozen=True)
class Secrets:
    secrets: tuple[Secret, ...]
    unsynced: frozenset[str]

    def items(self) -> frozenset[str]:
        return frozenset(secret.item for secret in self.secrets)

    def targets(self) -> list[Target]:
        return sorted({target for secret in self.secrets for target in secret.targets})

    def on(self, hosts: frozenset[str]) -> "Secrets":
        kept = [Secret(one.item, one.key, tuple(t for t in one.targets if t.host in hosts)) for one in self.secrets]
        return Secrets(tuple(one for one in kept if one.targets), self.unsynced)


def key_name(value: Any) -> str:
    if not isinstance(value, str) or not KEY_NAME.fullmatch(value):
        raise ValueError(f"{value!r} is no key name")
    return value


def mapping(value: Any, what: str) -> dict[Any, Any]:
    if not isinstance(value, dict):
        raise ValueError(what)
    return cast(dict[Any, Any], value)


def listed(value: Any, what: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(what)
    return cast(list[Any], value)


def target(key: str, entry: Any) -> Target:
    fields = mapping(entry, f"each target of {key} needs exactly host and app")
    if set(fields) != TARGET_FIELDS:
        raise ValueError(f"each target of {key} needs exactly host and app")
    if fields["host"] not in HOSTS or not isinstance(fields["app"], str) or not APP_NAME.fullmatch(fields["app"]):
        raise ValueError(f"{key} has a target with an unknown host or app")
    return Target(fields["host"], fields["app"])


def targets(key: str, entries: Any) -> tuple[Target, ...]:
    found = tuple(target(key, entry) for entry in listed(entries, f"{key} needs a list of targets"))
    if not found:
        raise ValueError(f"{key} needs a list of targets")
    if len(set(found)) != len(found):
        raise ValueError(f"{key} lists a target twice")
    return found


def section(entries: Any) -> list[tuple[str, tuple[Target, ...]]]:
    found = mapping(entries, "shared and per_app map key names to targets").items()
    return [(key_name(key), targets(key, value)) for key, value in found]


def load_secrets(path: Path) -> Secrets:
    sections = f"{path} needs exactly the sections {', '.join(sorted(SECTIONS))}"
    document = mapping(yaml.safe_load(path.read_text(encoding="utf-8")), sections)
    if set(document) != SECTIONS:
        raise ValueError(sections)
    shared = [Secret(key, key, found) for key, found in section(document["shared"])]
    per_app = [Secret(f"{key}@{one.app}", key, (one,)) for key, found in section(document["per_app"]) for one in found]
    unsynced = [key_name(key) for key in listed(document["unsynced"], "unsynced lists key names")]
    keys = [secret.key for secret in shared] + sorted({secret.key for secret in per_app}) + unsynced
    repeated = sorted({key for key in keys if keys.count(key) > 1})
    if repeated:
        raise ValueError(f"{', '.join(repeated)} appear more than once in {path}")
    items = [secret.item for secret in per_app]
    if len(set(items)) != len(items):
        raise ValueError(f"a per_app key in {path} lists one app on two hosts")
    return Secrets(tuple(shared + per_app), frozenset(unsynced))


def run(command: list[str], stdin: str, environment: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, input=stdin, env=environment, capture_output=True, text=True, check=False)


def checked(command: list[str], stdin: str, environment: dict[str, str], what: str) -> str:
    result = run(command, stdin, environment)
    if result.returncode != 0:
        raise SyncError(f"{what} failed with exit code {result.returncode}")
    return result.stdout


def only(entries: list[Any], name: str) -> str:
    found = [entry["id"] for entry in entries if entry["name"] == name]
    if len(found) != 1:
        raise SyncError(f"the vault shows {len(found)} entries named {name}")
    return found[0]


@dataclass(slots=True, frozen=True)
class Vault:
    binary: str
    environment: dict[str, str]

    def bw(self, arguments: list[str], stdin: str, what: str) -> str:
        return checked([self.binary, *arguments], stdin, self.environment, what)

    def listing(self, arguments: list[str]) -> list[Any]:
        return json.loads(self.bw(["list", *arguments], "", f"listing the vault's {arguments[0]}"))

    def collection(self) -> tuple[str, str]:
        organization = only(self.listing(["organizations"]), ORGANIZATION)
        return organization, only(self.listing(["collections", "--organizationid", organization]), COLLECTION)

    def logins(self, collection: str, names: frozenset[str]) -> dict[str, str]:
        found: dict[str, str] = {}
        for item in self.listing(["items", "--collectionid", collection]):
            name = item["name"]
            if name not in names:
                continue
            if name in found:
                raise SyncError(f"the vault holds {name} twice")
            if item["type"] != LOGIN or item["login"]["password"] is None:
                raise SyncError(f"the vault item {name} has no login password")
            found[name] = item["login"]["password"]
        return found

    def create(self, organization: str, collection: str, name: str, value: str) -> None:
        item: dict[str, Any] = {
            "organizationId": organization,
            "collectionIds": [collection],
            "folderId": None,
            "type": LOGIN,
            "name": name,
            "notes": None,
            "favorite": False,
            "fields": [],
            "login": {"uris": [], "username": None, "password": value, "totp": None},
            "reprompt": 0,
        }
        self.bw(["create", "item"], base64.b64encode(json.dumps(item).encode()).decode(), f"creating {name}")

    def lock(self) -> None:
        self.bw(["lock"], "", "locking the vault")


@dataclass(slots=True, frozen=True)
class Dokku:
    hosts: dict[str, str]

    def ssh(self, host: str, arguments: list[str], what: str) -> str:
        return checked([*DOKKU_SSH, self.hosts[host], *arguments], "", dict(os.environ), what)

    def awake(self) -> "Dokku":
        answering = {
            host: alias
            for host, alias in self.hosts.items()
            if host not in SOMETIMES_OFF or run([*DOKKU_SSH, alias, "version"], "", dict(os.environ)).returncode == 0
        }
        for host in sorted(self.hosts.keys() - answering.keys()):
            logger.info("%s does not answer, its secrets wait until it does", host)
        return Dokku(answering)

    def config(self, target: Target) -> dict[str, str]:
        return json.loads(self.ssh(target.host, ["config:export", "--format", "json", target.app], f"reading {target}"))

    def keys(self, target: Target) -> list[str]:
        return self.ssh(target.host, ["config:keys", target.app], f"listing the keys of {target}").split()

    def apps(self, host: str) -> list[str]:
        names = self.ssh(host, ["apps:list"], f"listing the apps on {host}").split()
        return [app for app in names if APP_NAME.fullmatch(app)]

    def set(self, target: Target, values: dict[str, str]) -> None:
        encoded = [f"{key}={base64.b64encode(value.encode()).decode()}" for key, value in sorted(values.items())]
        what = f"setting {', '.join(sorted(values))} on {target}"
        self.ssh(target.host, ["config:set", "--no-restart", "--encoded", target.app, *encoded], what)

    def restart(self, target: Target) -> bool:
        idle, after = IDLE[target.app] if target.app in IDLE else ALWAYS_IDLE
        script = RESTART.format(idle=idle, busy=BUSY, verb=restart_verb(target.app), after=after)
        command = ["bash", "-c", script, "restart", str(AUTODEPLOY_SCRIPT), self.hosts[target.host], target.app]
        result = run(command, "", dict(os.environ))
        if result.returncode not in (0, BUSY):
            raise SyncError(f"restarting {target} failed with exit code {result.returncode}")
        return result.returncode == 0


def restart_verb(app: str) -> str:
    return "rebuild" if app in REBUILT else "restart"


def credentials(path: Path) -> dict[str, str]:
    if not path.is_file() or stat.S_IMODE(path.stat().st_mode) != PRIVATE_MODE:
        raise SyncError(f"{path} must exist with mode 600")
    lines = [line.partition("=") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    found = {name: value for name, _, value in lines}
    if set(found) != CREDENTIALS:
        raise SyncError(f"{path} must set exactly {', '.join(sorted(CREDENTIALS))}")
    return found


def sync_vault(found: dict[str, str]) -> Vault:
    environment = os.environ | found | {"BITWARDENCLI_APPDATA_DIR": str(SYNC_BW_DATA), "BW_NOINTERACTION": "true"}
    vault = Vault(str(SYNC_BW), environment)
    status = json.loads(vault.bw(["status"], "", "reading the vault status"))
    if status["serverUrl"] != found["BW_SERVER"]:
        if status["status"] != "unauthenticated":
            raise SyncError("bw is signed in to another server, run bw logout")
        vault.bw(["config", "server", found["BW_SERVER"]], "", "setting the vault server")
    if status["status"] == "unauthenticated":
        vault.bw(["login", "--apikey"], "", "signing in to the vault")
    session = vault.bw(["unlock", "--passwordenv", "BW_PASSWORD", "--raw"], "", "unlocking the vault").strip()
    unlocked = Vault(vault.binary, environment | {"BW_SESSION": session})
    unlocked.bw(["sync"], "", "syncing the vault")
    return unlocked


def changes(
    secrets: Secrets, stored: dict[str, str], current: dict[Target, dict[str, str]]
) -> dict[Target, dict[str, str]]:
    planned: dict[Target, dict[str, str]] = {}
    for secret in secrets.secrets:
        for one in secret.targets:
            if secret.key not in current[one] or current[one][secret.key] != stored[secret.item]:
                planned.setdefault(one, {})[secret.key] = stored[secret.item]
    return planned


def drift(secrets: Secrets, keys: dict[Target, list[str]]) -> list[str]:
    synced = {(one, secret.key) for secret in secrets.secrets for one in secret.targets}
    return sorted(
        f"{key} on {one}"
        for one, names in keys.items()
        for key in names
        if SECRET_LIKE.search(key) and key not in secrets.unsynced and (one, key) not in synced
    )


def survey(dokku: Dokku, secrets: Secrets) -> tuple[dict[Target, dict[str, str]], dict[Target, list[str]]]:
    current = {one: dokku.config(one) for one in secrets.targets()}
    keys = {one: list(config) for one, config in current.items()}
    for host in sorted(dokku.hosts):
        for app in dokku.apps(host):
            if Target(host, app) not in keys:
                keys[Target(host, app)] = dokku.keys(Target(host, app))
    return current, keys


def load_pending(path: Path) -> set[Target]:
    if not path.is_file():
        return set()
    return {Target(host, app) for host, app in json.loads(path.read_text(encoding="utf-8"))}


def save_pending(path: Path, pending: set[Target]) -> None:
    path.write_text(json.dumps([[one.host, one.app] for one in sorted(pending)]), encoding="utf-8")


def stored_values(secrets: Secrets, found: dict[str, str]) -> dict[str, str]:
    vault = sync_vault(found)
    try:
        stored = vault.logins(vault.collection()[1], secrets.items())
    finally:
        vault.lock()
    missing = sorted(secrets.items() - set(stored))
    if missing:
        raise SyncError(f"the vault has no item {', '.join(missing)}")
    return stored


def apply(dokku: Dokku, planned: dict[Target, dict[str, str]], pending_path: Path) -> None:
    pending = load_pending(pending_path)
    asleep = {one for one in pending if one.host not in dokku.hosts}
    pending -= asleep
    for one, values in sorted(planned.items()):
        dokku.set(one, values)
        logger.info("set %s on %s", ", ".join(sorted(values)), one)
        pending.add(one)
        save_pending(pending_path, pending | asleep)
    for one in sorted(pending):
        if not dokku.restart(one):
            logger.info("%s is busy, restarting it at the next run", one)
            continue
        logger.info("ps:%s %s", restart_verb(one.app), one)
        pending.discard(one)
        save_pending(pending_path, pending | asleep)


def show(planned: dict[Target, dict[str, str]], pending: set[Target]) -> None:
    for one, values in sorted(planned.items()):
        logger.info("would set %s on %s", ", ".join(sorted(values)), one)
    for one in sorted(pending | set(planned)):
        logger.info("would ps:%s %s%s", restart_verb(one.app), one, " once it is idle" if one.app in IDLE else "")
    if not planned and not pending:
        logger.info("nothing to change")


def sync(secrets: Secrets, dokku: Dokku, credentials_path: Path, pending_path: Path, dry_run: bool) -> None:
    found = credentials(credentials_path)
    dokku = dokku.awake()
    secrets = secrets.on(frozenset(dokku.hosts))
    stored = stored_values(secrets, found)
    current, keys = survey(dokku, secrets)
    for unknown in drift(secrets, keys):
        logger.warning("%s looks like a secret but is not in secrets.yaml", unknown)
    planned = changes(secrets, stored, current)
    if dry_run:
        show(planned, load_pending(pending_path))
        return
    apply(dokku, planned, pending_path)


def dokku_values(secrets: Secrets, current: dict[Target, dict[str, str]]) -> dict[str, str]:
    values: dict[str, str] = {}
    problems: list[str] = []
    for secret in secrets.secrets:
        absent = [str(one) for one in secret.targets if secret.key not in current[one]]
        found = {current[one][secret.key] for one in secret.targets if secret.key in current[one]}
        if absent:
            problems.append(f"{secret.key} is missing on {', '.join(absent)}")
        elif len(found) > 1:
            problems.append(f"{secret.key} differs between its targets")
        else:
            values[secret.item] = found.pop()
    if problems:
        raise SyncError("; ".join(problems))
    return values


def migrate(secrets: Secrets, dokku: Dokku) -> None:
    if "BW_SESSION" not in os.environ:
        raise SyncError("export BW_SESSION from bw unlock --raw first")
    vault = Vault(OWNER_BW, dict(os.environ))
    vault.bw(["sync"], "", "syncing the vault")
    organization, collection = vault.collection()
    stored = vault.logins(collection, secrets.items())
    values = dokku_values(secrets, {one: dokku.config(one) for one in secrets.targets()})
    created = sorted(item for item in values if item not in stored)
    differing = sorted(item for item in values if item in stored and stored[item] != values[item])
    for item in created:
        vault.create(organization, collection, item, values[item])
    logger.info("created %d items: %s", len(created), ", ".join(created))
    logger.info("%d items were already in the vault", len(values) - len(created))
    if differing:
        raise SyncError(f"the vault keeps its own value for {', '.join(differing)}, which differs from dokku")


def locked_sync(secrets: Secrets, dokku: Dokku) -> None:
    with AUTODEPLOY_LOCK.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            logger.info("the autodeploy is running, syncing at the next run")
            return
        sync(secrets, dokku, SYNC_ENV, PENDING_FILE, False)
        FAILED_FILE.unlink(missing_ok=True)


def report(cause: str) -> None:
    command = ["bash", "-c", REPORT, "report", str(AUTODEPLOY_SCRIPT), REPORT_RULE, REPORT_SUBJECT, REPORT_TITLE, cause]
    if run(command, "", dict(os.environ)).returncode != 0:
        logger.error("the failure was not reported to Bugsink")


def report_repeated(cause: str, failed: Path) -> None:
    # the next run heals a server that was away for a moment, such as Mado rebooting, so only a second failure reports
    if failed.is_file():
        report(cause)
    failed.touch()


def configure_logging(handler: logging.Handler) -> None:
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync the Retro Speedlab secrets from Vaultwarden to dokku.")
    parser.add_argument("command", choices=["migrate", "sync"])
    parser.add_argument("--mado", required=True, help="the ssh target of Mado's dokku, the web server")
    parser.add_argument("--kura", required=True, help="the ssh alias of Kura's dokku, the data server")
    parser.add_argument("--kamado", required=True, help="the ssh alias of Kamado's dokku, the GPU server")
    parser.add_argument("--dry-run", action="store_true", help="show what sync would change")
    arguments = parser.parse_args()
    if arguments.command == "migrate" and arguments.dry_run:
        parser.error("--dry-run belongs to sync")
    scheduled = arguments.command == "sync" and not arguments.dry_run
    configure_logging(logging.FileHandler(LOG_FILE) if scheduled else logging.StreamHandler(sys.stdout))
    secrets = load_secrets(SECRETS_FILE)
    dokku = Dokku({"mado": arguments.mado, "kura": arguments.kura, "kamado": arguments.kamado})
    try:
        if arguments.command == "migrate":
            migrate(secrets, dokku)
        elif arguments.dry_run:
            sync(secrets, dokku, SYNC_ENV, PENDING_FILE, True)
        else:
            locked_sync(secrets, dokku)
    except (SyncError, *EXPECTED) as error:
        logger.error("%s: %s", type(error).__name__, error)
        if scheduled:
            report_repeated(f"{type(error).__name__}: {error}", FAILED_FILE)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
