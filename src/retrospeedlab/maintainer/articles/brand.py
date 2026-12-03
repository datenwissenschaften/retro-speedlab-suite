import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from retrospeedlab.maintainer.github import MAIN

PROMPTS = "web/branding/image-prompts.md"
REFERENCES = (
    "web/site/public/images/agents/agent-lead.webp",
    "web/site/public/images/agents/agent-engineer.webp",
    "web/site/public/images/backgrounds/steam-stage.webp",
)
STYLE = re.compile(r"^## Shared style block\s+^> (.+)$", re.MULTILINE)
TO_PNG = ("ffmpeg", "-loglevel", "error", "-i", "pipe:", "-f", "image2pipe", "-c:v", "png", "pipe:")


@dataclass(slots=True, frozen=True)
class Brand:
    style: str
    references: dict[str, bytes]


def shown(mirror: Path, path: str) -> bytes:
    command = ["git", "-C", str(mirror), "show", f"{MAIN}:{path}"]
    return subprocess.run(command, check=True, capture_output=True).stdout


def png(image: bytes) -> bytes:
    return subprocess.run(TO_PNG, input=image, check=True, capture_output=True).stdout


def style_of(prompts: str) -> str:
    found = STYLE.search(prompts)
    if found is None:
        raise ValueError(f"{PROMPTS} has no shared style block")
    return found[1]


def brand_of(mirror: Path) -> Brand:
    style = style_of(shown(mirror, PROMPTS).decode())
    return Brand(style, {f"{Path(path).stem}.png": png(shown(mirror, path)) for path in REFERENCES})
