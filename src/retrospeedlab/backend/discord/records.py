from loguru import logger

from retrospeedlab.utm import utm_link

from ..narration.moment import Moment
from .post import UTM_SOURCE, Announcement, announce
from .settings import DiscordSettings

TITLES = {"level": "🏆 Level beaten", "best": "⚡ New best", "closer": "📍 Closer to the goal"}
QUIET = ("closer",)
CAMPAIGN = "record"

Key = tuple[str, str]


def key(milestone: dict[str, str]) -> Key:
    return milestone["at"], milestone["text"]


class RecordHerald:
    def __init__(self, settings: DiscordSettings, link: str) -> None:
        self.settings = settings
        self.link = link
        self.seen: set[Key] = set()

    def fresh(self, previous: Moment | None, current: Moment) -> list[dict[str, str]]:
        milestones = current.milestones
        fresh = [] if previous is None else [milestone for milestone in milestones if key(milestone) not in self.seen]
        self.seen = {key(milestone) for milestone in milestones}
        return fresh

    async def observe(self, previous: Moment | None, current: Moment, kind: str | None) -> None:
        for milestone in self.fresh(previous, current):
            text = f"{current.game}, {current.category}. The AI found it on its own, live on stream."
            title = f"{TITLES[milestone['kind']]}: {milestone['text']}"
            role = None if milestone["kind"] in QUIET else self.settings.record_role
            link = utm_link(self.link, UTM_SOURCE, CAMPAIGN, f"{milestone['kind']}:{current.slug}")
            await announce(
                self.settings.token,
                Announcement(self.settings.records_channel, role, title, text, link),
            )
            logger.info(f"Discord: {title}")
