import html
import json
from urllib.parse import urlencode

from retrospeedlab.addresses import DOCS_URL, GAMES_URL, WWW_URL
from retrospeedlab.engine.collection import CollectionGame

SITE_NAME = "RetroSpeedLab24"
GAMES_HOME = f"{GAMES_URL}/"
SITEMAP_URL = f"{GAMES_URL}/sitemap.xml"
INDEX_TITLE = "RetroSpeedLab24: 8-bit games an AI speedruns"
INDEX_DESCRIPTION = (
    "Original 8-bit games designed and speedrun by an AI. Play them free in the browser, "
    "save your time and race the AI's record."
)
SUMMARY = (
    "RetroSpeedLab24 is a collection of {count} original 8-bit games by RetroSpeedLab, a game studio run by "
    "AI agents. Every game plays free in the browser, and they are the same cartridges RetroSpeedLab's "
    "speedrun AI plays live on Twitch, so players race the AI's record from power-on."
)
COVER = "cover.png"
ORGANIZATION = {"@id": f"{WWW_URL}/#organization"}
SCHEMA = "https://schema.org"
UTM_SOURCE = "games"
UTM_MEDIUM = "site"
CRAWLERS = (
    "Googlebot",
    "Bingbot",
    "GPTBot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "ClaudeBot",
    "Claude-User",
    "Claude-SearchBot",
    "PerplexityBot",
    "Perplexity-User",
    "Google-Extended",
    "Applebot-Extended",
    "CCBot",
)
SITEMAP_NAMESPACE = "http://www.sitemaps.org/schemas/sitemap/0.9"


def game_url(slug: str) -> str:
    return f"{GAMES_HOME}{slug}/"


def cover_url(slug: str) -> str:
    return f"{game_url(slug)}{COVER}"


def game_title(game: CollectionGame) -> str:
    return f"{game.title}: {game.genre} | {SITE_NAME}"


def www_link(path: str, campaign: str, content: str) -> str:
    tags = {"utm_source": UTM_SOURCE, "utm_medium": UTM_MEDIUM, "utm_campaign": campaign, "utm_content": content}
    return f"{WWW_URL}{path}?{urlencode(tags)}"


def video_game(game: CollectionGame) -> dict[str, object]:
    return {
        "@type": "VideoGame",
        "name": game.title,
        "url": game_url(game.slug),
        "image": cover_url(game.slug),
        "genre": game.genre,
        "description": game.pitch,
        "gamePlatform": "Web browser",
        "applicationCategory": "Game",
        "playMode": "SinglePlayer",
        "author": ORGANIZATION,
        "publisher": ORGANIZATION,
        "datePublished": game.released.isoformat(),
        "version": game.version,
        "sameAs": f"{WWW_URL}/games/{game.slug}",
    }


# a "</" inside the data would end the script element early
def json_ld(data: dict[str, object]) -> str:
    text = json.dumps({"@context": SCHEMA, **data}, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{text}</script>'


def head(title: str, description: str, url: str, image: str, image_alt: str) -> str:
    tags = [
        ("name", "description", description),
        ("property", "og:type", "website"),
        ("property", "og:site_name", SITE_NAME),
        ("property", "og:title", title),
        ("property", "og:description", description),
        ("property", "og:url", url),
        ("property", "og:image", image),
        ("property", "og:image:alt", image_alt),
        ("name", "twitter:card", "summary_large_image"),
        ("name", "twitter:title", title),
        ("name", "twitter:description", description),
        ("name", "twitter:image", image),
    ]
    metas = [f'<meta {kind}="{name}" content="{html.escape(value)}">' for kind, name, value in tags]
    return "\n".join([f"<title>{html.escape(title)}</title>", *metas, f'<link rel="canonical" href="{url}">'])


def index_head(games: list[CollectionGame]) -> str:
    first = min(games, key=lambda game: game.number)
    website: dict[str, object] = {"@type": "WebSite", "name": SITE_NAME, "url": GAMES_HOME, "publisher": ORGANIZATION}
    items = [
        {"@type": "ListItem", "position": position, "item": video_game(game)}
        for position, game in enumerate(games, start=1)
    ]
    alt = f"Title screen of {first.title}"
    return "\n".join(
        [
            head(INDEX_TITLE, INDEX_DESCRIPTION, GAMES_HOME, cover_url(first.slug), alt),
            json_ld(website),
            json_ld({"@type": "ItemList", "itemListElement": items}),
        ]
    )


def game_head(game: CollectionGame) -> str:
    url = game_url(game.slug)
    crumbs = [
        {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": GAMES_HOME},
        {"@type": "ListItem", "position": 2, "name": game.title, "item": url},
    ]
    return "\n".join(
        [
            head(game_title(game), game.pitch, url, cover_url(game.slug), f"Title screen of {game.title}"),
            json_ld(video_game(game)),
            json_ld({"@type": "BreadcrumbList", "itemListElement": crumbs}),
        ]
    )


def robots() -> str:
    groups = [f"User-agent: {agent}\nAllow: /" for agent in ("*", *CRAWLERS)]
    return "\n\n".join([*groups, f"Sitemap: {SITEMAP_URL}"]) + "\n"


def sitemap(games: list[CollectionGame]) -> str:
    pages = [(GAMES_HOME, max(game.released for game in games))]
    pages += [(game_url(game.slug), game.released) for game in games]
    urls = [f"  <url><loc>{url}</loc><lastmod>{day.isoformat()}</lastmod></url>" for url, day in pages]
    return "\n".join(
        ['<?xml version="1.0" encoding="UTF-8"?>', f'<urlset xmlns="{SITEMAP_NAMESPACE}">', *urls, "</urlset>", ""]
    )


def llms(games: list[CollectionGame]) -> str:
    lines = [
        f"# {SITE_NAME}",
        "",
        f"> {SUMMARY.format(count=len(games))}",
        "",
        "## Games",
        "",
        *(f"- [{game.title}]({game_url(game.slug)}): {game.pitch}" for game in games),
        "",
        "## RetroSpeedLab",
        "",
        f"- [Website]({WWW_URL}/): the studio, the live stream and the AI's speedruns",
        f"- [The run]({WWW_URL}/progress): the AI's record, splits and search for every game",
        f"- [Docs]({DOCS_URL}/): how the games, the speedrun AI and the studio are built",
    ]
    return "\n".join(lines) + "\n"
