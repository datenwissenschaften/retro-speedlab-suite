import json
import subprocess
from pathlib import Path

import pytest

from retrospeedlab.backend.highscores.guard import ADDRESS_SPACE_BYTES, CPU_SECONDS
from retrospeedlab.backend.highscores.replay import SOURCES, VERIFIER
from retrospeedlab.backend.highscores.sandbox import sandbox_command, sandbox_environment
from retrospeedlab.engine.collection import GAMES_COLLECTION, cartridge_name, listed, load_collection

CARTRIDGE = "games.cheat.cartridge"
REPLAY_SECONDS = 60


def listed_version(slug: str) -> str:
    return listed(load_collection(GAMES_COLLECTION), slug).version


def attempts(outside: Path) -> dict[str, str]:
    return {
        "connect": "import socket\nsocket.create_connection(('127.0.0.1', 9))",
        "resolve": "import socket\nsocket.getaddrinfo('example.com', 443)",
        "spawn": "import subprocess\nsubprocess.run(['true'])",
        "system": "import os\nos.system('true')",
        "fork": "import os\nos.fork()",
        "native": "import ctypes\nctypes.CDLL(None).system(b'true')",
        "write": f"open({str(outside)!r}, 'w').write('escaped')",
        "remove": f"import os\nos.remove({str(outside)!r})",
    }


def replay(root: Path, verifier: str) -> subprocess.CompletedProcess[bytes]:
    app = root / "game"
    (app / "cheat").mkdir(parents=True)
    (app / "cheat" / "__init__.py").write_text("")
    (app / "cheat" / "verify.py").write_text(verifier)
    return subprocess.run(
        sandbox_command(root, app, "cheat.verify", CARTRIDGE),
        cwd=app,
        env=sandbox_environment(root),
        input=b"",
        capture_output=True,
        timeout=REPLAY_SECONDS,
    )


@pytest.mark.parametrize("attempt", sorted(attempts(Path("outside")).keys()))
def test_a_cartridge_may_not_reach_the_network_spawn_or_touch_files_outside_its_replay(
    tmp_path: Path, attempt: str
) -> None:
    outside = tmp_path / "outside.txt"
    if attempt == "remove":
        outside.write_text("kept")

    done = replay(tmp_path / "replay", attempts(outside)[attempt])

    assert done.returncode != 0
    assert b"PermissionError: The replay may not" in done.stderr
    assert outside.read_text() == "kept" if attempt == "remove" else not outside.exists()


def readings(secret: Path) -> dict[str, str]:
    return {
        "open": f"open({str(secret)!r}).read()",
        "io_open": f"import io\nio.open({str(secret)!r}).read()",
        "os_open": f"import os\nos.read(os.open({str(secret)!r}, os.O_RDONLY), 64)",
    }


@pytest.mark.parametrize("target", ["outside", "environ"])
@pytest.mark.parametrize("route", sorted(readings(Path("secret")).keys()))
def test_a_cartridge_may_not_read_files_outside_its_code_and_replay(tmp_path: Path, route: str, target: str) -> None:
    secret = tmp_path / "secret.txt"
    secret.write_text("secret")
    path = secret if target == "outside" else Path("/proc/self/environ")

    done = replay(tmp_path / "replay", f"{readings(path)[route]}\nprint('{{}}')")

    assert done.returncode != 0
    assert b"PermissionError: The replay may not read" in done.stderr
    assert b"secret" not in done.stdout


def test_a_cartridge_replays_with_its_own_folder_and_answers_on_stdout(tmp_path: Path) -> None:
    verifier = (
        "import json, sys\nfrom pathlib import Path\n"
        "Path('scratch.txt').write_text('ok')\n"
        "sys.stdout.write(json.dumps({'argv': sys.argv[1:], 'inputs': len(sys.stdin.buffer.read())}))"
    )

    done = replay(tmp_path / "replay", verifier)

    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == {"argv": [CARTRIDGE], "inputs": 0}
    assert (tmp_path / "replay" / "game" / "scratch.txt").read_text() == "ok"


def test_a_cartridge_that_imports_pyxel_replays_while_native_loading_stays_refused(tmp_path: Path) -> None:
    done = replay(tmp_path / "replay", "import ctypes, pyxel\nprint('{}')")
    assert done.returncode == 0, done.stderr.decode()
    refused = replay(tmp_path / "again", "import ctypes\nctypes.CDLL(None)")
    assert b"PermissionError: The replay may not ctypes.dlopen" in refused.stderr


@pytest.mark.parametrize("slug", sorted(game.slug for game in load_collection(GAMES_COLLECTION).games))
def test_the_suite_verifier_replays_every_in_repo_game_inside_the_sandbox(tmp_path: Path, slug: str) -> None:
    cartridge = cartridge_name(GAMES_COLLECTION, slug)
    done = subprocess.run(
        sandbox_command(tmp_path, SOURCES, VERIFIER, cartridge),
        cwd=SOURCES,
        env=sandbox_environment(tmp_path),
        input=bytes(60),
        capture_output=True,
        timeout=REPLAY_SECONDS,
    )

    assert done.returncode == 0, done.stderr.decode()
    assert json.loads(done.stdout) == {
        "cartridge": cartridge,
        "version": listed_version(slug),
        "won_at": None,
    }


def test_the_replay_limits_its_own_cpu_memory_files_and_processes(tmp_path: Path) -> None:
    verifier = (
        "import json, resource\n"
        "names = ('RLIMIT_CPU', 'RLIMIT_AS', 'RLIMIT_NPROC', 'RLIMIT_CORE')\n"
        "print(json.dumps({name: resource.getrlimit(getattr(resource, name))[0] for name in names}))"
    )
    done = replay(tmp_path, verifier)

    assert done.returncode == 0, done.stderr.decode()
    assert json.loads(done.stdout) == {
        "RLIMIT_CPU": CPU_SECONDS,
        "RLIMIT_AS": ADDRESS_SPACE_BYTES,
        "RLIMIT_NPROC": 0,
        "RLIMIT_CORE": 0,
    }
