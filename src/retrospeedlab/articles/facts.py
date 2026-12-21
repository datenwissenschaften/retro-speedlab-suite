import json
import re
import subprocess
from html import unescape
from pathlib import Path
from typing import Any

import httpx

TIMEOUT_SECONDS = 60.0
SVG_TEXT = re.compile(r"<text\b[^>]*>([^<]*)</text>")
NUMBER = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")
LARGEST_UNCHECKED = 10
HISTORY_CHARACTERS = 50000
HISTORY_FORMAT = "%h %ad %s%n%b"
SCALES = (1, 1 / 60, 1 / 3600, 100, 1 / 1e3, 1 / 1e6, 1 / 1e9, 1 / 2**20, 1 / 2**30)
DECIMALS = (0, 1, 2)


def gathered(api: str, endpoints: tuple[str, ...]) -> dict[str, Any]:
    with httpx.Client(base_url=api, timeout=TIMEOUT_SECONDS) as client:
        return {endpoint: client.get(f"/{endpoint}").raise_for_status().json() for endpoint in endpoints}


def history(mirror: Path, days: int) -> str:
    log = ["git", "-C", str(mirror), "log", f"--since={days}.days", f"--format={HISTORY_FORMAT}", "--date=short"]
    return subprocess.run(log, check=True, capture_output=True, text=True).stdout[:HISTORY_CHARACTERS]


def normal(number: str) -> str:
    plain = number.replace(",", "")
    return plain.rstrip("0").rstrip(".") if "." in plain else plain


def readings(value: float) -> set[str]:
    return {normal(f"{value * scale:.{digits}f}") for scale in SCALES for digits in DECIMALS}


def known(facts: dict[str, Any], log: str) -> set[str]:
    values = [float(normal(found)) for found in NUMBER.findall(f"{facts_text(facts)} {log}")]
    return {reading for value in values for reading in readings(value)}


# a reader sees &#160; as a space, so a character reference is no number to check
def unverified(text: str, sources: set[str]) -> list[str]:
    found = [normal(number) for number in NUMBER.findall(unescape(text))]
    checked = [number for number in found if float(number) > LARGEST_UNCHECKED and number not in sources]
    return list(dict.fromkeys(checked))


def shown_text(svg: str) -> str:
    return " ".join(SVG_TEXT.findall(svg))


def facts_text(facts: dict[str, Any]) -> str:
    return json.dumps(facts, separators=(",", ":"))
