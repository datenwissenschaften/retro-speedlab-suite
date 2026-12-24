from dataclasses import dataclass
from typing import Any

FINAL = ("published", "dismissed")
LINES = {
    "draft": "🤖 My critic is reading it. It goes out on its own once it passes and this week has room.",
    "approved": "⏳ Waiting for the website to update, then LinkedIn and dev.to.",
    "rendered": "🧪 Dry run: nothing went out. What would have gone out is in payloads.json.",
    "published": "✅ Published.",
    "dismissed": "✋ My critic held it back.",
}
# the backend's error is already the plain reason, and the publisher retries a stopped step every hour
WAITING = "⏸ Waiting: {reason} I'll try again in an hour."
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
        return WAITING.format(reason=state["error"])
    return LINES[state["status"]]


# one line in the owner's Discord channel each time the article's state changes
def article_notice(shown: Shown, state: dict[str, Any]) -> str:
    links = " · ".join(f"[{label}](<{state[field]}>)" for field, label in LINKS if state[field] is not None)
    told = f"📰 **{shown.title}** · {status_line(state)}"
    return f"{told}\n{links}" if links else told


def renew_notice(expires: str, url: str) -> str:
    return RENEW.format(expires=expires, url=url)
