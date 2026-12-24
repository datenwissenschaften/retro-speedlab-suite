import json
import re
import subprocess
from collections.abc import Iterator
from html import unescape
from pathlib import Path
from typing import Any, cast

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


def tables(value: Any) -> Iterator[list[dict[str, Any]]]:
    if isinstance(value, dict):
        for item in cast(dict[str, Any], value).values():
            yield from tables(item)
    if isinstance(value, list):
        items = cast(list[Any], value)
        if items and all(isinstance(row, dict) for row in items):
            yield cast(list[dict[str, Any]], items)
        for item in items:
            yield from tables(item)


# a draft may total a column over a table or over the rows that share a label, such as every AI replay
def totals(rows: list[dict[str, Any]]) -> Iterator[float]:
    labels = {(name, value) for row in rows for name, value in row.items() if isinstance(value, str)}
    groups = [rows, *([row for row in rows if row.get(name) == value] for name, value in labels)]
    columns = {name for row in rows for name, value in row.items() if type(value) in (int, float)}
    for group in groups:
        for column in columns:
            yield sum(row[column] for row in group if type(row.get(column)) in (int, float))


def known(facts: dict[str, Any], log: str) -> set[str]:
    values = [float(normal(found)) for found in NUMBER.findall(f"{facts_text(facts)} {log}")]
    values += [total for rows in tables(facts) for total in totals(rows)]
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
