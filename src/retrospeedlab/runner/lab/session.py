import subprocess
from dataclasses import dataclass
from pathlib import Path

from loguru import logger

from retrospeedlab.runner.settings import LabSettings
from retrospeedlab.runner.turn import run_until
from retrospeedlab.search.lab.agent import as_agent
from retrospeedlab.search.lab.save import LOADERS

PROMPT = Path(__file__).with_name("PROMPT.md")
TOOLS = ("Agent", "Bash", "Read", "Edit", "Write", "Glob", "Grep")
SECRET_FILES = ("config.yaml", "lab.yaml")
SECONDS_PER_MINUTE = 60
MILLISECONDS_PER_MINUTE = 60_000
WAIT_FOR_SUBAGENTS = {"CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": "0"}
BASH_TIMEOUTS = ("BASH_DEFAULT_TIMEOUT_MS", "BASH_MAX_TIMEOUT_MS")
EVERY_AGENT_PROCESS = ["kill", "-KILL", "-1"]
WRAP_UP = (
    "The time for this lab run is up. Commit only what passes the checks and still replays, "
    "write the report as the prompt says and stop."
)


@dataclass(slots=True, frozen=True)
class Session:
    clone: Path
    game_dir: Path
    log: Path
    environment: dict[str, str]


def claude_command(lab: LabSettings, session: Session, prompt: list[str]) -> list[str]:
    hidden = [f"Read(/{session.game_dir / name})" for name in SECRET_FILES]
    saved_only = [f"Edit(/{session.game_dir / name})" for name in LOADERS]
    return as_agent(
        [
            *("claude", "-p", *prompt, "--model", lab.model, "--permission-mode", "acceptEdits"),
            *("--allowedTools", *TOOLS, "--disallowedTools", "Bash(git push:*)", *hidden, *saved_only),
            *("--add-dir", str(session.game_dir), "--output-format", "stream-json", "--verbose"),
        ]
    )


def stop_agent() -> None:
    # the agent's leftover processes could change the clone after its checks; kill exits 1 when none is left
    subprocess.run(as_agent(EVERY_AGENT_PROCESS), check=False)


def check_timeouts(lab: LabSettings) -> dict[str, str]:
    return dict.fromkeys(BASH_TIMEOUTS, str(lab.check_minutes * MILLISECONDS_PER_MINUTE))


def claude_round(lab: LabSettings, session: Session, prompt: list[str], minutes: int) -> bool:
    with session.log.open("ab") as output:
        code = run_until(
            claude_command(lab, session, prompt),
            {**session.environment, **WAIT_FOR_SUBAGENTS, **check_timeouts(lab)},
            session.clone,
            output,
            minutes * SECONDS_PER_MINUTE,
        )
    if code is None:
        logger.warning(f"The lab session ran out of its {minutes} minutes")
        return False
    logger.info(f"The lab session ended with exit code {code}")
    return True


def work(lab: LabSettings, session: Session, prompt: str) -> None:
    if not claude_round(lab, session, [prompt], lab.minutes - lab.wrap_up_minutes):
        claude_round(lab, session, ["--continue", WRAP_UP], lab.wrap_up_minutes)
    stop_agent()
