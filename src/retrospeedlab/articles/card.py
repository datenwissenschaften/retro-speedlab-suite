from dataclasses import dataclass
from typing import Any

from retrospeedlab.console import Component, card, link, row, text

FINAL = ("published", "dismissed")
LINKEDIN_SHOWN = 2200
ERROR_SHOWN = 300
TITLE = "Article · {title}"
RENEW_TITLE = "LinkedIn sign-in"
LINES = {
    "draft": "🤖 The critic reviews it; it publishes on its own once it passes and no article went out this week.",
    "approved": "⏳ Publishing: the blog first, then LinkedIn and dev.to once the page is live.",
    "rendered": "🧪 Dry run: nothing was sent; the exact commit and API payloads are in its payloads.json.",
    "published": "✅ Published.",
    "dismissed": "Held by the critic.",
}
LINKS = (("blog_url", "Blog"), ("linkedin_url", "LinkedIn"), ("devto_url", "dev.to"))


@dataclass(slots=True, frozen=True)
class Shown:
    title: str
    description: str
    linkedin: str
    words: int


def status_line(state: dict[str, Any]) -> str:
    if state["status"] == "failed":
        return f"⚠️ Stopped: {str(state['error'])[:ERROR_SHOWN]} It retries that step every hour."
    return LINES[state["status"]]


def article_card(shown: Shown, slug: str, state: dict[str, Any]) -> list[Component]:
    linkedin = shown.linkedin if len(shown.linkedin) <= LINKEDIN_SHOWN else f"{shown.linkedin[:LINKEDIN_SHOWN]}…"
    words = f"{shown.words} words · every number above 10 was found in the lake facts or the git history"
    lines = [
        text("status", status_line(state), "caption"),
        text("description", shown.description, "body"),
        text("words", words, "caption"),
        text("files", f"Preview, Markdown and facts: articles/{slug}/ in the maintainer's workspace", "caption"),
        text("linkedin", f"LinkedIn text:\n{linkedin}", "body"),
    ]
    found = [link(f"open_{field}", label, state[field]) for field, label in LINKS if state[field] is not None]
    return card([*lines, row("links", found)] if found else lines)


def renew_card(expires: str, url: str) -> list[Component]:
    return card(
        [
            text("expires", f"🔑 LinkedIn sign-in expires on {expires}", "body"),
            text(
                "why",
                "Renew keeps the weekly articles posting to your profile; it takes one LinkedIn sign-in.",
                "caption",
            ),
            link("renew", "Renew", url),
        ]
    )
