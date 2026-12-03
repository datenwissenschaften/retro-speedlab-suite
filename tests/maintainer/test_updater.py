import hashlib
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from retrospeedlab.maintainer import gate, updater
from retrospeedlab.maintainer.ops import TABLE as OPS_TABLE
from retrospeedlab.maintainer.updater import Refused, signed_message, verified

BACKEND = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))
PUBLIC = BACKEND.public_key().public_bytes_raw()
TABLE = 'hosts = ["main", "home-lab"]\n'
COMMIT = "0123456789abcdef0123456789abcdef01234567"


def approval(signer: Ed25519PrivateKey, host: str, expiry: int, table: str) -> dict[str, Any]:
    digest, nonce = hashlib.sha256(table.encode()).hexdigest(), "ab" * 16
    signature = signer.sign(signed_message(host, COMMIT, digest, expiry, nonce)).hex()
    return {
        "host": host,
        "commit": COMMIT,
        "digest": digest,
        "expiry": expiry,
        "nonce": nonce,
        "signature": signature,
        "table": table,
    }


def refusal(given: dict[str, Any], used: dict[str, int]) -> str:
    with pytest.raises(Refused) as raised:
        verified(given, PUBLIC, "main", int(time.time()), used)
    return str(raised.value)


def test_a_backend_signed_approval_gives_its_table_once() -> None:
    now, used = int(time.time()), dict[str, int]()
    given = approval(BACKEND, "main", now + 600, TABLE)

    assert verified(given, PUBLIC, "main", now, used) == TABLE
    assert refusal(given, used) == "the approval was used already"


def test_forged_expired_foreign_or_tampered_approvals_are_refused() -> None:
    now = int(time.time())
    fresh = approval(BACKEND, "main", now + 600, TABLE)

    assert refusal(approval(Ed25519PrivateKey.generate(), "main", now + 600, TABLE), {}) == (
        "the backend did not sign this approval"
    )
    assert refusal(approval(BACKEND, "main", now - 1, TABLE), {}) == "the approval has expired or lasts too long"
    assert refusal(approval(BACKEND, "main", now + 3600, TABLE), {}) == "the approval has expired or lasts too long"
    assert refusal(approval(BACKEND, "home-lab", now + 600, TABLE), {}) == "the approval is for home-lab, not main"
    assert refusal({**fresh, "table": TABLE + "[verbs.shell]\n"}, {}) == "the table does not match its signed digest"
    assert refusal({**fresh, "digest": "0" * 64}, {}) == "the backend did not sign this approval"
    assert refusal({**fresh, "commit": "f" * 40}, {}) == "the backend did not sign this approval"
    assert refusal({**fresh, "signature": "zz"}, {}) == "the signature is not hex"
    assert refusal({**fresh, "expiry": str(now + 600)}, {}) == "the approval has the wrong shape"
    assert refusal({**fresh, "extra": 1}, {}) == "the approval has the wrong shape"


def test_the_updater_installs_no_table_whose_step_runs_a_program_off_the_allowlist(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    table = OPS_TABLE.read_text(encoding="utf-8").replace('"/usr/bin/sha256sum"', '"/bin/sh"')
    installed_table = tmp_path / "verbs.toml"
    installed_table.write_text("kept", encoding="utf-8")
    monkeypatch.setattr(updater, "TABLE", installed_table)
    monkeypatch.setattr(updater, "SUDOERS", tmp_path / "maintainer-ops")
    monkeypatch.setattr(updater, "GATE", [sys.executable, str(Path(gate.__file__))])

    def chown(path: Path, user: str, group: str) -> None:
        assert (user, group) == ("root", updater.GROUP)

    monkeypatch.setattr(updater.shutil, "chown", chown)

    with pytest.raises(Refused, match="/bin/sh is not a program the ops gate runs"):
        updater.installed(table)

    assert installed_table.read_text(encoding="utf-8") == "kept"
    assert sorted(path.name for path in tmp_path.iterdir()) == ["verbs.toml"]
