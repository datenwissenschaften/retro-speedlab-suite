from base64 import b64encode
from datetime import date

import httpx
import yaml

from retrospeedlab.utm import utm_links

from .model import Article
from .settings import ARTICLE, BOT_NOTE, COVER, WEBSITE_BRANCH, WEBSITE_REPOSITORY, file_path, post_url

GITHUB_API = "https://api.github.com"
TIMEOUT_SECONDS = 60.0
FILE_MODE = "100644"
BLOG = "blog"
APPROVED_BY = "Passed by the critic of RetroSpeedLab's autonomous publishing."


def blog_markdown(article: Article, day: date) -> str:
    front = {
        "title": article.title,
        "description": article.description,
        "date": day.isoformat(),
        "tags": article.tags,
        "cover": file_path(article.slug, COVER),
        "coverAlt": article.cover_alt,
    }
    header = yaml.safe_dump(front, allow_unicode=True, sort_keys=False)
    return f"---\n{header}---\n\n*{BOT_NOTE}*\n\n{utm_links(article.markdown.strip(), BLOG, ARTICLE, article.slug)}\n"


def website_files(article: Article, day: date) -> dict[str, str]:
    markdown = b64encode(blog_markdown(article, day).encode()).decode()
    images = {f"public{file_path(article.slug, name)}": data for name, data in article.files.items()}
    return {f"src/content/blog/{article.slug}.md": markdown, **images}


def commit_message(article: Article) -> str:
    return f"feat(blog): {article.title}\n\n{post_url(article.slug)}\n\n{APPROVED_BY}"


def github(token: str) -> httpx.AsyncClient:
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    return httpx.AsyncClient(
        base_url=f"{GITHUB_API}/repos/{WEBSITE_REPOSITORY}", headers=headers, timeout=TIMEOUT_SECONDS
    )


async def commit(token: str, files: dict[str, str], message: str) -> str:
    async with github(token) as client:
        head = (await client.get(f"/git/ref/heads/{WEBSITE_BRANCH}")).raise_for_status().json()["object"]["sha"]
        base = (await client.get(f"/git/commits/{head}")).raise_for_status().json()["tree"]["sha"]
        tree = []
        for path, content in files.items():
            blob = await client.post("/git/blobs", json={"content": content, "encoding": "base64"})
            tree.append({"path": path, "mode": FILE_MODE, "type": "blob", "sha": blob.raise_for_status().json()["sha"]})
        made = (await client.post("/git/trees", json={"base_tree": base, "tree": tree})).raise_for_status()
        body = {"message": message, "tree": made.json()["sha"], "parents": [head]}
        created = (await client.post("/git/commits", json=body)).raise_for_status().json()["sha"]
        (await client.patch(f"/git/refs/heads/{WEBSITE_BRANCH}", json={"sha": created})).raise_for_status()
    return created


async def is_live(slug: str) -> bool:
    async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
        response = await client.get(post_url(slug))
    return response.status_code == httpx.codes.OK
