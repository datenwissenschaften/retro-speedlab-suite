from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse

from atproto import Client, Request, client_utils, models
from PIL import Image

from ..short.layout import HEIGHT, WIDTH
from .posted import LINK_DESCRIPTION, LINK_TITLE, Performance, Posted

PUBLIC_API = "https://public.api.bsky.app"
POST_URL = "https://bsky.app/profile/{handle}/post/{key}"
BLOB_LIMIT = 1_000_000
JPEG_QUALITY = 85
# httpx waits 5 s by default, too short to upload a Short or a picture to Bluesky
TIMEOUT_SECONDS = 300.0


def signed_in(settings: dict[str, str]) -> Client:
    client = Client(request=Request(timeout=TIMEOUT_SECONDS))
    client.login(settings["handle"], settings["app_password"])
    return client


def tagged(builder: client_utils.TextBuilder, tags: tuple[str, ...]) -> client_utils.TextBuilder:
    for tag in tags:
        builder.text(" ").tag(f"#{tag}", tag)
    return builder


def within_blob_limit(image: bytes) -> bytes:
    if len(image) <= BLOB_LIMIT:
        return image
    jpeg = BytesIO()
    Image.open(BytesIO(image)).convert("RGB").save(jpeg, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    if jpeg.tell() > BLOB_LIMIT:
        raise ValueError(f"The picture is {jpeg.tell()} bytes even as JPEG, over Bluesky's {BLOB_LIMIT} byte limit")
    return jpeg.getvalue()


def link_card(client: Client, link: str, image: bytes | None) -> models.AppBskyEmbedExternal.Main:
    thumb = None if image is None else client.upload_blob(within_blob_limit(image)).blob
    external = models.AppBskyEmbedExternal.External(
        uri=link, title=LINK_TITLE, description=LINK_DESCRIPTION, thumb=thumb
    )
    return models.AppBskyEmbedExternal.Main(external=external)


def posted(settings: dict[str, str], created: models.AppBskyFeedPost.CreateRecordResponse) -> Posted:
    key = created.uri.rsplit("/", 1)[-1]
    return Posted(created.uri, POST_URL.format(handle=settings["handle"], key=key))


def publish(settings: dict[str, str], text: str, tags: tuple[str, ...], link: str, image: bytes | None) -> Posted:
    client = signed_in(settings)
    builder = tagged(client_utils.TextBuilder().text(text), tags)
    return posted(settings, client.send_post(text=builder, embed=link_card(client, link, image)))


def publish_video(settings: dict[str, str], text: str, tags: tuple[str, ...], link: str, video: Path) -> Posted:
    client = signed_in(settings)
    builder = tagged(client_utils.TextBuilder().text(f"{text} ").link(urlparse(link).netloc, link), tags)
    ratio = models.AppBskyEmbedDefs.AspectRatio(width=WIDTH, height=HEIGHT)
    created = client.send_video(builder, video.read_bytes(), video_alt=text, video_aspect_ratio=ratio)
    return posted(settings, created)


def performance(settings: dict[str, str], post_id: str) -> Performance:
    post = Client(base_url=PUBLIC_API).get_posts([post_id]).posts[0]
    return Performance(
        views=None,
        likes=post.like_count or 0,
        reposts=post.repost_count,
        replies=post.reply_count,
        average_view_seconds=None,
        subscribers_gained=None,
    )
