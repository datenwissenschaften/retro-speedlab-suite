from dataclasses import dataclass

from .post import post

LONGEST_MESSAGE = 2000
# Discord's message flag that hides link previews: the owner reads the line, not a card of the page it links
SUPPRESS_EMBEDS = 4


# the owner's channel, the one repo-steward reads and posts its digest in; the backend tells the owner there too
@dataclass(slots=True, frozen=True)
class OwnerChannel:
    token: str
    channel: str
    owner: str


def told(owner: OwnerChannel, text: str, mention: bool) -> dict[str, object]:
    if not mention:
        return {"content": text[:LONGEST_MESSAGE], "allowed_mentions": {"parse": []}, "flags": SUPPRESS_EMBEDS}
    return {
        "content": f"<@{owner.owner}> {text}"[:LONGEST_MESSAGE],
        "allowed_mentions": {"users": [owner.owner]},
        "flags": SUPPRESS_EMBEDS,
    }


# only what needs the owner's own hand, such as an account sign-in, mentions them
async def tell(owner: OwnerChannel, text: str, mention: bool) -> None:
    await post(owner.token, owner.channel, told(owner, text, mention))
