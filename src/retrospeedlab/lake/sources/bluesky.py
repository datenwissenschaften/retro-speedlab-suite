from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

from retrospeedlab.lake.sources.http import client, get_json
from retrospeedlab.lake.sources.number import Number
from retrospeedlab.lake.sources.record import SourceRecord

API = "https://public.api.bsky.app"
FEED = "/xrpc/app.bsky.feed.getAuthorFeed"
PROFILE = "/xrpc/app.bsky.actor.getProfile"
PAGE_SIZE = 100
HANDLE = "retrospeedlab.bsky.social"


@dataclass(frozen=True, slots=True)
class BlueskyPost:
    uri: str
    text: str
    created_at: datetime
    likes: int
    reposts: int
    replies: int
    quotes: int
    followers: int

    @property
    def record(self) -> SourceRecord:
        return SourceRecord(self.uri, asdict(self))


def post_of(item: dict[str, Any], followers: int) -> BlueskyPost:
    post = item["post"]
    return BlueskyPost(
        post["uri"],
        post["record"]["text"],
        datetime.fromisoformat(post["record"]["createdAt"]),
        post["likeCount"],
        post["repostCount"],
        post["replyCount"],
        post["quoteCount"],
        followers,
    )


def bluesky_posts() -> list[BlueskyPost]:
    params: dict[str, Any] = {"actor": HANDLE, "limit": PAGE_SIZE}
    posts: list[BlueskyPost] = []
    with client(API, {}) as session:
        followers = get_json(session, PROFILE, {"actor": HANDLE})["followersCount"]
        while True:
            page = get_json(session, FEED, params)
            posts += [post_of(item, followers) for item in page["feed"] if "reason" not in item]
            if "cursor" not in page or not page["feed"]:
                return posts
            params = {**params, "cursor": page["cursor"]}


def bluesky_numbers() -> list[Number]:
    with client(API, {}) as session:
        profile = get_json(session, PROFILE, {"actor": HANDLE})
    likes = sum(post.likes for post in bluesky_posts())
    return [
        Number("followers", "Followers", profile["followersCount"], "", "on Bluesky"),
        Number("likes", "Likes", likes, "", "on all posts"),
    ]
