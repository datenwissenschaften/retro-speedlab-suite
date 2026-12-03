import json
from pathlib import Path
from xml.etree import ElementTree

from deploy.coverage.badges import BRASS, MINT, Badge, build, svg

PYTEST_JUNIT = '<testsuites><testsuite tests="40" failures="1" errors="1" skipped="3"/></testsuites>'
VITEST_JUNIT = '<testsuites tests="12"><testsuite tests="7" failures="0" errors="0" skipped="0"/>' + (
    '<testsuite tests="5" failures="0" errors="0" skipped="1"/></testsuites>'
)
BADGES = [
    "games",
    "last-commit",
    "licence",
    "node",
    "pyright",
    "python",
    "python-coverage",
    "ruff",
    "tests",
    "web-coverage",
]


def reports(folder: Path) -> tuple[Path, Path, list[Path]]:
    python = folder / "coverage.xml"
    python.write_text('<coverage line-rate="0.8712"/>', encoding="utf-8")
    web = folder / "coverage-summary.json"
    web.write_text(json.dumps({"total": {"lines": {"pct": 72.4}}}), encoding="utf-8")
    junit = [folder / "junit-python.xml", folder / "junit-web.xml"]
    junit[0].write_text(PYTEST_JUNIT, encoding="utf-8")
    junit[1].write_text(VITEST_JUNIT, encoding="utf-8")
    return python, web, junit


def shown(badge: Path) -> tuple[list[str], str]:
    root = ElementTree.parse(badge).getroot()
    texts = [text.text or "" for text in root.iter("{http://www.w3.org/2000/svg}text")]
    colour = [rect.attrib["fill"] for rect in root.iter("{http://www.w3.org/2000/svg}rect")][1]
    return texts, colour


def test_the_badges_show_the_coverage_the_passed_tests_and_the_product_facts(tmp_path: Path) -> None:
    python, web, junit = reports(tmp_path)
    build(tmp_path / "badges", python, web, "2026-12-02", junit)

    assert sorted(badge.stem for badge in (tmp_path / "badges").iterdir()) == BADGES
    assert shown(tmp_path / "badges" / "python-coverage.svg") == (["python coverage", "87%"], MINT)
    assert shown(tmp_path / "badges" / "web-coverage.svg") == (["web coverage", "72%"], BRASS)
    assert shown(tmp_path / "badges" / "tests.svg") == (["tests", "46 passed"], MINT)
    assert shown(tmp_path / "badges" / "last-commit.svg") == (["last commit", "2026-12-02"], BRASS)
    assert shown(tmp_path / "badges" / "games.svg") == (["games", "24"], BRASS)


def test_a_badge_grows_with_its_text_and_escapes_it() -> None:
    short = ElementTree.fromstring(svg(Badge("a", "a", "1", MINT)))
    long = ElementTree.fromstring(svg(Badge("b", "a & b", "<10>", MINT)))

    assert int(long.attrib["width"]) > int(short.attrib["width"])
    assert long.attrib["aria-label"] == "a & b: <10>"
