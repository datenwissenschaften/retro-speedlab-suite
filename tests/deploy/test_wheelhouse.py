import hashlib
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

DEPLOY = Path(__file__).parents[2] / "deploy"
WHEELHOUSE = DEPLOY / "wheelhouse.sh"
JAR = "delta-storage-4.4.1.jar"
JAVA = "OpenJDK21U-jre_x64_linux_hotspot_21.0.13_9.tar.gz"
CLAUDE_CODE = "claude-code-linux-x64-2.1.316.tgz"
PINS = "jinja2==3.1.6\npyyaml==6.0.5 ; sys_platform == 'linux'\naim-ui==3.29.1\n"
# what the wheelhouse already holds: old pins stay, names differ in case and separators
HELD = [
    "Jinja2-3.1.6-py3-none-any.whl",
    "pyyaml-6.0.3-cp312-cp312-manylinux_2_17_x86_64.whl",
    "aim-ui-3.29.1.tar.gz",
    "setuptools-80.9.0-py3-none-any.whl",
    "wheel-0.45.1-py3-none-any.whl",
    "hatchling-1.27.0-py3-none-any.whl",
    "editables-0.5-py3-none-any.whl",
    f"spark-jars/{JAR}",
    f"java/{JAVA}",
    CLAUDE_CODE,
]
# stand-ins for uv and curl: uvx records what it downloads, curl writes the bytes the locks pin
FAKES = {
    "uv": 'printf "%s" "${PINS}"',
    "uvx": 'echo "uvx $*" >>"${CALLS}"; [[ "$*" != *"${FAILING}"* ]]',
    "curl": 'echo "curl ${*: -1}" >>"${CALLS}"; printf pinned >"${*: -2:1}"',
}


@dataclass(slots=True, frozen=True)
class Kura:
    suite: Path
    wheelhouse: Path
    calls: Path
    tools: Path

    def fill(self, failing: str, pins: str = PINS) -> subprocess.CompletedProcess[str]:
        environment = {
            "PATH": f"{self.tools}{os.pathsep}{os.environ['PATH']}",
            "WHEELHOUSE_DIR": str(self.wheelhouse),
            "CALLS": str(self.calls),
            "PINS": pins,
            "FAILING": failing,
        }
        script = self.suite / "deploy" / WHEELHOUSE.name
        return subprocess.run(["bash", str(script)], env=environment, capture_output=True, text=True, check=False)

    def called(self) -> list[str]:
        return self.calls.read_text(encoding="utf-8").splitlines() if self.calls.is_file() else []


@pytest.fixture
def kura(tmp_path: Path) -> Kura:
    suite, wheelhouse, tools = tmp_path / "suite", tmp_path / "wheelhouse", tmp_path / "tools"
    (suite / "deploy" / "lake").mkdir(parents=True)
    (suite / "deploy" / "runner").mkdir()
    tools.mkdir()
    shutil.copy(WHEELHOUSE, suite / "deploy" / WHEELHOUSE.name)
    pinned = hashlib.sha256(b"pinned").hexdigest()
    dockerfile = f"ARG CLAUDE_CODE={CLAUDE_CODE}\nARG CLAUDE_CODE_SHA256={pinned}\n"
    (suite / "deploy" / "runner" / "Dockerfile").write_text(dockerfile, encoding="utf-8")
    (suite / "deploy" / "lake" / "jars.lock").write_text(f"{pinned} io.delta delta-storage 4.4.1\n", encoding="utf-8")
    (suite / "deploy" / "lake" / "java.lock").write_text(f"{pinned} {JAVA}\n", encoding="utf-8")
    for name, body in FAKES.items():
        (tools / name).write_text(f"#!/usr/bin/env bash\n{body}\n", encoding="utf-8")
        (tools / name).chmod(0o755)
    for held in HELD:
        (wheelhouse / held).parent.mkdir(parents=True, exist_ok=True)
        (wheelhouse / held).write_text(held, encoding="utf-8")
    return Kura(suite, wheelhouse, tmp_path / "calls", tools)


def test_a_full_wheelhouse_downloads_nothing(kura: Kura) -> None:
    (kura.wheelhouse / "pyyaml-6.0.5-cp312-cp312-manylinux_2_17_x86_64.whl").touch()
    filled = kura.fill("none")
    assert filled.returncode == 0, filled.stderr
    assert kura.called() == []
    assert "0 downloads" in filled.stdout


# uv.lock moved to pyyaml 6.0.5 while the wheelhouse held 6.0.3, so the runner build failed (27 Dec)
def test_only_a_missing_pin_is_downloaded_and_the_old_one_stays(kura: Kura) -> None:
    filled = kura.fill("none")
    assert filled.returncode == 0, filled.stderr
    [download] = kura.called()
    assert download.startswith("uvx --from pip==25.3 pip download") and download.endswith(" pyyaml==6.0.5")
    assert (kura.wheelhouse / HELD[1]).is_file()
    assert "pyyaml==6.0.5: fetching" in filled.stdout


def test_missing_jars_java_and_claude_code_are_fetched_checked_and_kept_once_complete(kura: Kura) -> None:
    (kura.wheelhouse / "pyyaml-6.0.5-cp312-cp312-manylinux_2_17_x86_64.whl").touch()
    for held in (f"spark-jars/{JAR}", f"java/{JAVA}", CLAUDE_CODE):
        (kura.wheelhouse / held).unlink()
    filled = kura.fill("none")
    assert filled.returncode == 0, filled.stderr
    assert [call.split("/")[-1] for call in kura.called()] == [JAR, "eclipse", CLAUDE_CODE]
    for held in (f"spark-jars/{JAR}", f"java/{JAVA}", CLAUDE_CODE):
        assert (kura.wheelhouse / held).read_text(encoding="utf-8") == "pinned"
    assert not list(kura.wheelhouse.rglob("*.part"))


def test_the_claude_code_pin_is_the_one_the_runner_build_checks() -> None:
    dockerfile = (DEPLOY / "runner" / "Dockerfile").read_text(encoding="utf-8")
    assert f"\nARG CLAUDE_CODE={CLAUDE_CODE}\nARG CLAUDE_CODE_SHA256=" in dockerfile


def test_a_failed_download_fails_loud(kura: Kura) -> None:
    filled = kura.fill("pyyaml==6.0.5")
    assert filled.returncode != 0
    assert "pyyaml==6.0.5: could not be downloaded" in filled.stderr


# the runner takes torch from the PyTorch CPU index on Linux and the PyPI build elsewhere, which Kamado never installs
def test_a_local_version_comes_from_the_locks_own_index_and_other_platforms_pins_are_skipped(kura: Kura) -> None:
    (kura.wheelhouse / "pyyaml-6.0.5-cp312-cp312-manylinux_2_17_x86_64.whl").touch()
    pins = (
        "--index-url https://pypi.org/simple\n--extra-index-url https://download.pytorch.org/whl/cpu\n"
        f"{PINS}torch==2.15.0 ; sys_platform != 'linux'\ntorch==2.15.0+cpu ; sys_platform == 'linux'\n"
    )
    filled = kura.fill("none", pins)
    assert filled.returncode == 0, filled.stderr
    [download] = kura.called()
    assert " --index-url https://download.pytorch.org/whl/cpu " in download and download.endswith(" torch==2.15.0+cpu")
