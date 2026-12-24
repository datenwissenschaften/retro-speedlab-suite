import re
from base64 import b64decode
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import quote, urlencode

import httpx

from retrospeedlab.addresses import API_URL
from retrospeedlab.utm import utm_links

from .model import Article
from .settings import ARTICLE, BOT_NOTE, COVER, ArticleKeys, post_url

AUTHORIZE_URL = "https://www.linkedin.com/oauth/v2/authorization"
TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
USERINFO_URL = "https://api.linkedin.com/v2/userinfo"
REST_API = "https://api.linkedin.com/rest"
REDIRECT_URI = f"{API_URL}/articles/linkedin/callback"
SCOPES = "openid profile w_member_social"
VERSION = "202611"
POST_URL = "https://www.linkedin.com/feed/update/{urn}/"
PERSON = "urn:li:person:{id}"
LINKEDIN = "linkedin"
TIMEOUT_SECONDS = 60.0
RESERVED = re.compile(r"[|{}@\[\]()<>\\*_~]|#(?!\w)")


def authorize_url(keys: ArticleKeys, state: str) -> str:
    query = {
        "response_type": "code",
        "client_id": keys.linkedin_client_id,
        "redirect_uri": REDIRECT_URI,
        "state": state,
        "scope": SCOPES,
    }
    return f"{AUTHORIZE_URL}?{urlencode(query, quote_via=quote)}"


async def granted(keys: ArticleKeys, code: str, now: datetime) -> tuple[str, str, datetime]:
    form = {
        "grant_type": "authorization_code",
        "code": code,
        "client_id": keys.linkedin_client_id,
        "client_secret": keys.linkedin_client_secret,
        "redirect_uri": REDIRECT_URI,
    }
    async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
        grant = (await client.post(TOKEN_URL, data=form)).raise_for_status().json()
        bearer = {"Authorization": f"Bearer {grant['access_token']}"}
        member = (await client.get(USERINFO_URL, headers=bearer)).raise_for_status().json()
    return grant["access_token"], PERSON.format(id=member["sub"]), now + timedelta(seconds=grant["expires_in"])


def little_text(text: str) -> str:
    return RESERVED.sub(lambda found: f"\\{found[0]}", text)


def post_body(article: Article, person: str, image: str) -> dict[str, Any]:
    text = utm_links(article.linkedin.strip(), LINKEDIN, ARTICLE, article.slug)
    return {
        "author": person,
        # the feed preview shows only the first lines, so the note comes after the post
        "commentary": little_text(f"{text}\n\n{BOT_NOTE}\n\n{post_url(article.slug)}"),
        "visibility": "PUBLIC",
        "distribution": {"feedDistribution": "MAIN_FEED", "targetEntities": [], "thirdPartyDistributionChannels": []},
        "content": {"media": {"id": image, "altText": article.cover_alt}},
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False,
    }


def rest_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "LinkedIn-Version": VERSION, "X-Restli-Protocol-Version": "2.0.0"}


async def post(article: Article, token: str, person: str) -> str:
    headers = rest_headers(token)
    async with httpx.AsyncClient(base_url=REST_API, headers=headers, timeout=TIMEOUT_SECONDS) as client:
        upload = {"initializeUploadRequest": {"owner": person}}
        started = (await client.post("/images", params={"action": "initializeUpload"}, json=upload)).raise_for_status()
        image = started.json()["value"]
        cover = b64decode(article.files[COVER])
        (await client.put(image["uploadUrl"], content=cover, headers={"Content-Type": "image/jpeg"})).raise_for_status()
        created = (await client.post("/posts", json=post_body(article, person, image["image"]))).raise_for_status()
    return POST_URL.format(urn=created.headers["x-restli-id"])
