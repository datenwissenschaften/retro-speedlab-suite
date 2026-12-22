from dataclasses import dataclass
from typing import Any

FINAL = ("published", "dismissed")
ERROR_SHOWN = 300
LINES = {
    "draft": "🤖 The critic reviews it; it publishes on its own once it passes and no article went out this week.",
    "approved": "⏳ Publishing: the blog first, then LinkedIn and dev.to once the page is live.",
    "rendered": "🧪 Dry run: nothing was sent; the exact commit and API payloads are in its payloads.json.",
    "published": "✅ Published.",
    "dismissed": "Held by the critic.",
}
LINKS = (("blog_url", "Blog"), ("linkedin_url", "LinkedIn"), ("devto_url", "dev.to"))
RENEW = "🔑 The LinkedIn sign-in expires on {expires}: renew it at {url} so the weekly articles keep posting."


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


# one line in the owner's Discord channel each time the article's state changes
def article_notice(shown: Shown, state: dict[str, Any]) -> str:
    links = " · ".join(f"[{label}](<{state[field]}>)" for field, label in LINKS if state[field] is not None)
    told = f"📰 **{shown.title}** · {status_line(state)}"
    return f"{told}\n{links}" if links else told


def renew_notice(expires: str, url: str) -> str:
    return RENEW.format(expires=expires, url=url)
