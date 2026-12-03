from dataclasses import dataclass
from typing import Any

from retrospeedlab.maintainer.interface.components import Component, caption, card, divided, link, row, text

FINAL = ("published", "dismissed")
LINKEDIN_SHOWN = 2200
ERROR_SHOWN = 300
LINES = {
    "draft": "🤖 The critic reviews it; it publishes on its own once it passes and no article went out this week.",
    "approved": "⏳ Publishing: the blog first, then LinkedIn and dev.to once the page is live.",
    "rendered": "🧪 Dry run: nothing was sent; the exact commit and API payloads are in the thread.",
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


def links(state: dict[str, Any]) -> list[Component]:
    return row([link(label, state[field]) for field, label in LINKS if state[field] is not None])


def article_card(shown: Shown, state: dict[str, Any]) -> Component:
    linkedin = shown.linkedin if len(shown.linkedin) <= LINKEDIN_SHOWN else f"{shown.linkedin[:LINKEDIN_SHOWN]}…"
    return card(
        [
            text(f"📝 Article · {shown.title}"),
            caption(status_line(state)),
            text(shown.description),
            caption(f"{shown.words} words · every number above 10 was found in the lake facts or the git history"),
            *divided([text(f"**LinkedIn text**\n{linkedin}")]),
            *links(state),
        ]
    )


def renew_card(expires: str, url: str) -> Component:
    return card(
        [
            text(f"🔑 LinkedIn sign-in expires on {expires}"),
            caption("Renew keeps the weekly articles posting to your profile; it takes one LinkedIn sign-in."),
            *row([link("Renew", url)]),
        ]
    )
