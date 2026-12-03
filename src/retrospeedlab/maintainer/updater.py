#!/usr/bin/python3 -I
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import syslog
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

API = "https://api.retrospeedlab.com/maintainer/ops-approvals/{host}"
CONFIG = Path("/etc/ops-gate")
TABLE = CONFIG / "verbs.toml"
HOST = CONFIG / "host"
BACKEND_KEY = CONFIG / "backend.pub"
SUDOERS = Path("/etc/sudoers.d/maintainer-ops")
STATE = Path("/var/lib/ops-updater/used.json")
GATE = ["/usr/local/bin/ops-gate"]
VISUDO = "/usr/sbin/visudo"
GROUP = "maintainer-ops"
PURPOSE = "retro-speedlab-ops-enable"
APPROVAL_SECONDS = 900
TIMEOUT_SECONDS = 20
PRIVATE = 0o600
HEX = re.compile(r"[0-9a-f]+")
FIELDS = {"host": str, "commit": str, "digest": str, "expiry": int, "nonce": str, "signature": str, "table": str}


class Refused(Exception):
    pass


def signed_message(host: str, commit: str, digest: str, expiry: int, nonce: str) -> bytes:
    return "\n".join([PURPOSE, host, commit, digest, str(expiry), nonce]).encode()


def verified(approval: dict[str, Any], key: bytes, host: str, now: int, used: dict[str, int]) -> str:
    if set(approval) != set(FIELDS) or not all(isinstance(approval[name], kind) for name, kind in FIELDS.items()):
        raise Refused("the approval has the wrong shape")
    if approval["host"] != host:
        raise Refused(f"the approval is for {approval['host']}, not {host}")
    if not now < approval["expiry"] <= now + APPROVAL_SECONDS:
        raise Refused("the approval has expired or lasts too long")
    if not HEX.fullmatch(approval["signature"]):
        raise Refused("the signature is not hex")
    message = signed_message(host, approval["commit"], approval["digest"], approval["expiry"], approval["nonce"])
    try:
        Ed25519PublicKey.from_public_bytes(key).verify(bytes.fromhex(approval["signature"]), message)
    except (InvalidSignature, ValueError) as error:
        raise Refused("the backend did not sign this approval") from error
    if approval["nonce"] in used:
        raise Refused("the approval was used already")
    if hashlib.sha256(approval["table"].encode()).hexdigest() != approval["digest"]:
        raise Refused("the table does not match its signed digest")
    for old in [nonce for nonce, until in used.items() if until <= now]:
        del used[old]
    used[approval["nonce"]] = approval["expiry"]
    return approval["table"]


def replaced(path: Path, content: str) -> None:
    written = path.with_name(f".{path.name}.new")
    written.touch(mode=PRIVATE)
    written.write_text(content, encoding="utf-8")
    written.replace(path)


def placed(content: str, target: Path, mode: int, group: str) -> Path:
    written = Path(tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.")[1])
    written.write_text(content, encoding="utf-8")
    written.chmod(mode)
    shutil.chown(written, "root", group)
    return written


def installed(table: str) -> None:
    staged = placed(table, TABLE, 0o640, GROUP)
    generated = subprocess.run([*GATE, "--sudoers", str(staged)], capture_output=True, text=True, check=False)
    if generated.returncode != 0:
        staged.unlink()
        raise Refused(f"the installed gate cannot read this table: {generated.stderr.strip()[-300:]}")
    sudoers = placed(generated.stdout, SUDOERS.with_name("maintainer-ops-new"), 0o440, "root")
    if subprocess.run([VISUDO, "--check", "--quiet", f"--file={sudoers}"], check=False).returncode != 0:
        staged.unlink()
        sudoers.unlink()
        raise Refused("visudo rejected the generated sudoers drop-in")
    os.replace(sudoers, SUDOERS)
    os.replace(staged, TABLE)


def waiting(host: str) -> list[dict[str, Any]]:
    with urllib.request.urlopen(API.format(host=host), timeout=TIMEOUT_SECONDS) as response:
        return json.loads(response.read())


def update() -> int:
    syslog.openlog("ops-updater", syslog.LOG_PID, syslog.LOG_AUTH)
    host, key = HOST.read_text(encoding="utf-8").strip(), bytes.fromhex(BACKEND_KEY.read_text(encoding="utf-8").strip())
    with STATE.with_suffix(".lock").open("a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        used: dict[str, int] = json.loads(STATE.read_text(encoding="utf-8"))
        for approval in waiting(host):
            try:
                table = verified(approval, key, host, int(time.time()), used)
                replaced(STATE, json.dumps(used))
                installed(table)
            except Refused as refused:
                syslog.syslog(syslog.LOG_WARNING, f"refused an approval: {refused}")
                continue
            syslog.syslog(syslog.LOG_NOTICE, f"installed the ops table of {approval['commit']} ({approval['digest']})")
    return 0


if __name__ == "__main__":
    sys.exit(update())
