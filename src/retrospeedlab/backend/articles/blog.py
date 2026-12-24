from base64 import b64decode, b64encode
from datetime import date, datetime
from typing import Any

import httpx
import yaml

from retrospeedlab.addresses import SUITE_REPOSITORY, WWW_URL
from retrospeedlab.utm import utm_links

from .model import Article
from .settings import (
    ARTICLE,
    BOT_NOTE,
    COVER,
    SUITE_ACCESS,
    WEBSITE_ACCESS,
    WEBSITE_BRANCH,
    WEBSITE_REPOSITORY,
    file_path,
    post_url,
    suite_post_url,
)

GITHUB_API = "https://api.github.com"
TIMEOUT_SECONDS = 60.0
JPEG = "image/jpeg"
FILE_MODE = "100644"
BLOG = "blog"
APPROVED_BY = "Passed by the critic of RetroSpeedLab's autonomous publishing."
SUITE_POSTS = "web/site/blog/posts"
SUITE_PUBLIC = "web/site/public"
SITEMAP = f"{SUITE_PUBLIC}/sitemap.xml"
BLOG_INDEX = f"    <url>\n        <loc>{WWW_URL}/blog</loc>\n    </url>\n"
ACCESS = {SUITE_REPOSITORY: SUITE_ACCESS, WEBSITE_REPOSITORY: WEBSITE_ACCESS}
SUITE_OWNER = SUITE_REPOSITORY.split("/")[0]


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
    markdown = encoded(blog_markdown(article, day))
    images = {f"public{file_path(article.slug, name)}": data for name, data in article.files.items()}
    return {f"src/content/blog/{article.slug}.md": markdown, **images}


def encoded(text: str) -> str:
    return b64encode(text.encode()).decode()


def listed(sitemap: str, slug: str) -> str:
    entry = f"    <url>\n        <loc>{suite_post_url(slug)}</loc>\n    </url>\n"
    if entry in sitemap:
        return sitemap
    if BLOG_INDEX not in sitemap:
        raise LookupError(f"{SITEMAP} has no {WWW_URL}/blog entry")
    # the newest post follows the blog index, as the site lists posts newest first
    return sitemap.replace(BLOG_INDEX, BLOG_INDEX + entry)


def suite_files(article: Article, day: date, sitemap: str) -> dict[str, str]:
    images = {f"{SUITE_PUBLIC}{file_path(article.slug, name)}": data for name, data in article.files.items()}
    return {
        f"{SUITE_POSTS}/{article.slug}.md": encoded(blog_markdown(article, day)),
        **images,
        SITEMAP: encoded(listed(sitemap, article.slug)),
    }


def commit_message(article: Article) -> str:
    return f"feat(blog): {article.title}\n\n{post_url(article.slug)}\n\n{APPROVED_BY}"


def suite_branch(slug: str) -> str:
    return f"blog/{slug}"


def github(token: str, repository: str) -> httpx.AsyncClient:
    async def refused(response: httpx.Response) -> None:
        if response.status_code == httpx.codes.FORBIDDEN:
            needed = f"WEBSITE_GITHUB_TOKEN needs {ACCESS[repository]} on {repository}"
            message = f"GitHub refused {response.request.method} {response.url}: {needed}"
            raise httpx.HTTPStatusError(message, request=response.request, response=response)
        if response.status_code == httpx.codes.UNPROCESSABLE_ENTITY:
            # only the body says why, such as a branch rule or a pull request without commits
            await response.aread()
            message = f"GitHub refused {response.request.method} {response.url}: {response.text}"
            raise httpx.HTTPStatusError(message, request=response.request, response=response)

    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    return httpx.AsyncClient(
        base_url=f"{GITHUB_API}/repos/{repository}",
        headers=headers,
        timeout=TIMEOUT_SECONDS,
        event_hooks={"response": [refused]},
    )


async def suite_sitemap(token: str) -> str:
    async with github(token, SUITE_REPOSITORY) as client:
        found = await client.get(f"/contents/{SITEMAP}", params={"ref": WEBSITE_BRANCH})
    return b64decode(found.raise_for_status().json()["content"]).decode()


async def committed(client: httpx.AsyncClient, files: dict[str, str], message: str) -> str:
    head = (await client.get(f"/git/ref/heads/{WEBSITE_BRANCH}")).raise_for_status().json()["object"]["sha"]
    base = (await client.get(f"/git/commits/{head}")).raise_for_status().json()["tree"]["sha"]
    tree = []
    for path, content in files.items():
        blob = await client.post("/git/blobs", json={"content": content, "encoding": "base64"})
        tree.append({"path": path, "mode": FILE_MODE, "type": "blob", "sha": blob.raise_for_status().json()["sha"]})
    made = (await client.post("/git/trees", json={"base_tree": base, "tree": tree})).raise_for_status()
    body = {"message": message, "tree": made.json()["sha"], "parents": [head]}
    return (await client.post("/git/commits", json=body)).raise_for_status().json()["sha"]


async def commit(token: str, repository: str, files: dict[str, str], message: str) -> None:
    async with github(token, repository) as client:
        created = await committed(client, files, message)
        (await client.patch(f"/git/refs/heads/{WEBSITE_BRANCH}", json={"sha": created})).raise_for_status()


async def pull_request(client: httpx.AsyncClient, branch: str) -> dict[str, Any] | None:
    found = await client.get("/pulls", params={"head": f"{SUITE_OWNER}:{branch}", "state": "all"})
    pulls = found.raise_for_status().json()
    return pulls[0] if pulls else None


async def propose(token: str, branch: str, files: dict[str, str], message: str) -> None:
    async with github(token, SUITE_REPOSITORY) as client:
        if await pull_request(client, branch) is not None:
            return
        found = await client.get(f"/git/ref/heads/{branch}")
        if found.status_code == httpx.codes.NOT_FOUND:
            created = await committed(client, files, message)
            (await client.post("/git/refs", json={"ref": f"refs/heads/{branch}", "sha": created})).raise_for_status()
        else:
            found.raise_for_status()
        title, _, body = message.partition("\n\n")
        pull = {"title": title, "head": branch, "base": WEBSITE_BRANCH, "body": body}
        (await client.post("/pulls", json=pull)).raise_for_status()


async def merged(token: str, branch: str) -> datetime | None:
    async with github(token, SUITE_REPOSITORY) as client:
        pull = await pull_request(client, branch)
    if pull is None:
        raise LookupError(f"{SUITE_REPOSITORY} has no pull request from {branch}")
    if pull["merged_at"] is not None:
        return datetime.fromisoformat(pull["merged_at"])
    if pull["state"] == "closed":
        raise LookupError(f"{pull['html_url']} was closed without merging")
    return None


async def is_live(slug: str) -> bool:
    async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
        page = await client.get(post_url(slug))
        cover = await client.get(f"{WWW_URL}{file_path(slug, COVER)}")
    # www.retrospeedlab.com answers every path with its app page, so only the deployed cover proves the post is out
    return (
        page.status_code == httpx.codes.OK
        and cover.status_code == httpx.codes.OK
        and cover.headers.get("content-type") == JPEG
    )
