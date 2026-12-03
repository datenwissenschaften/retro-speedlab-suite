import html
import json
from dataclasses import dataclass
from pathlib import Path
from string import Template
from xml.etree import ElementTree

import typer
from loguru import logger

INK = "#1d171c"
BRASS = "#e6b85c"
MINT = "#61e7cf"
GOOD_COVERAGE = 80
CHARACTER_WIDTH = 7
PADDING = 6
BADGE = Template("""<svg xmlns="http://www.w3.org/2000/svg" width="$width" height="20" role="img" aria-label="$text">
<title>$text</title>
<rect width="$label_width" height="20" fill="$ink"/>
<rect x="$label_width" width="$value_width" height="20" fill="$colour"/>
<g font-family="DejaVu Sans Mono,Menlo,Consolas,monospace" font-size="11" text-anchor="middle">
<text x="$label_x" y="14" fill="$brass">$label</text>
<text x="$value_x" y="14" fill="$ink">$value</text>
</g>
</svg>
""")


@dataclass(slots=True, frozen=True)
class Badge:
    name: str
    label: str
    value: str
    colour: str


FACTS = (
    Badge("python", "python", "3.12", BRASS),
    Badge("node", "node", "22", BRASS),
    Badge("pyright", "pyright", "strict", BRASS),
    Badge("ruff", "code style", "ruff", BRASS),
    Badge("licence", "licence", "MIT", BRASS),
    Badge("games", "games", "24", BRASS),
)

app = typer.Typer()


def width(text: str) -> int:
    return len(text) * CHARACTER_WIDTH + 2 * PADDING


def svg(badge: Badge) -> str:
    label_width, value_width = width(badge.label), width(badge.value)
    return BADGE.substitute(
        width=label_width + value_width,
        label_width=label_width,
        value_width=value_width,
        label_x=label_width / 2,
        value_x=label_width + value_width / 2,
        text=html.escape(f"{badge.label}: {badge.value}"),
        label=html.escape(badge.label),
        value=html.escape(badge.value),
        colour=badge.colour,
        ink=INK,
        brass=BRASS,
    )


def coverage(name: str, percent: float) -> Badge:
    return Badge(f"{name}-coverage", f"{name} coverage", f"{percent:.0f}%", MINT if percent >= GOOD_COVERAGE else BRASS)


def python_percent(report: Path) -> float:
    return float(ElementTree.parse(report).getroot().attrib["line-rate"]) * 100


def web_percent(summary: Path) -> float:
    return float(json.loads(summary.read_text(encoding="utf-8"))["total"]["lines"]["pct"])


def passed(reports: list[Path]) -> int:
    suites = [suite.attrib for report in reports for suite in ElementTree.parse(report).getroot().iter("testsuite")]
    return sum(
        int(suite["tests"]) - int(suite["failures"]) - int(suite["errors"]) - int(suite["skipped"]) for suite in suites
    )


def badges(python_report: Path, web_summary: Path, junit: list[Path], last_commit: str) -> list[Badge]:
    return [
        coverage("python", python_percent(python_report)),
        coverage("web", web_percent(web_summary)),
        Badge("tests", "tests", f"{passed(junit)} passed", MINT),
        Badge("last-commit", "last commit", last_commit, BRASS),
        *FACTS,
    ]


@app.command()
def build(output: Path, python_report: Path, web_summary: Path, last_commit: str, junit: list[Path]) -> None:
    output.mkdir(parents=True, exist_ok=True)
    for badge in badges(python_report, web_summary, junit, last_commit):
        (output / f"{badge.name}.svg").write_text(svg(badge), encoding="utf-8")
        logger.info("{}: {}", badge.label, badge.value)


if __name__ == "__main__":
    app()
