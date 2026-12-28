import json
from pathlib import Path
from statistics import mean

from repo_steward.state import loaded, saved

from retrospeedlab.articles.topics import SERENDIPITY

TITLES_FILE = "titles.json"
# each style needs this many articles with dev.to views before the learner trusts their mean
MIN_MEASURED = 2
STYLES = {
    "statement": "Write the title as a plain statement of what the article shows, with its most telling number.",
    "question": "Write the title as the question a reader would type into a search box, which the article answers.",
}


# each drafted article's slug with its title style: the experiment's arms
def styled(folder: Path) -> dict[str, str]:
    return loaded(
        folder / TITLES_FILE,
        lambda document: {str(slug): str(style) for slug, style in document.items()},
        dict[str, str](),
    )


# the style whose articles drew more dev.to views, once both have enough; the other one draft in five
def title_style(folder: Path, draw: float, views: dict[str, int]) -> str:
    arms = styled(folder)
    drafted = {style: [slug for slug, arm in arms.items() if arm == style] for style in STYLES}
    measured = {style: [views[slug] for slug in slugs if slug in views] for style, slugs in drafted.items()}
    if any(len(seen) < MIN_MEASURED for seen in measured.values()):
        return min(STYLES, key=lambda style: len(drafted[style]))
    ranked = sorted(STYLES, key=lambda style: mean(measured[style]), reverse=True)
    return ranked[1] if draw < SERENDIPITY else ranked[0]


def record(folder: Path, slug: str, style: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    saved(folder / TITLES_FILE, json.dumps({**styled(folder), slug: style}))
