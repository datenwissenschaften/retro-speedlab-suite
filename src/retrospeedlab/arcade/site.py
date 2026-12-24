import hashlib
import html
import re
import shutil
import subprocess
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from itertools import repeat
from pathlib import Path
from string import Template

import msgspec
import typer
from loguru import logger

from retrospeedlab.addresses import UMAMI_URL
from retrospeedlab.arcade import seo
from retrospeedlab.arcade.console import cartridge, frames, save_png
from retrospeedlab.engine.collection import GAMES_COLLECTION, CollectionGame, cartridge_name, load_collection
from retrospeedlab.engine.launcher import install_launcher
from retrospeedlab.engine.pad import packed
from retrospeedlab.engine.player import CONTROLS, MOVE_KEYS, MOVE_PAD, MUTE_LABEL, PAUSE_LABEL, RESTART_LABEL
from retrospeedlab.engine.route import Route
from retrospeedlab.engine.screen import HEADLESS
from retrospeedlab.engine.verify import won_at
from retrospeedlab.engine.web import PAGE, build_web
from retrospeedlab.experiments import EXPERIMENTS
from retrospeedlab.games.speedrun.routes import RUNS, format_route, load_route, route_frames

PAGE_TEMPLATE = Path(__file__).with_name("site.html")
PANEL_TEMPLATE = Path(__file__).with_name("controls.html")
TRACKING_SCRIPT = "tracking.js"
LAUNCHER = "pyxel"
HOME = "../"
HIGHSCORE_TEMPLATE = Path(__file__).with_name("highscore.html")
RATING_TEMPLATE = Path(__file__).with_name("rating.html")
NOTICE_TEMPLATE = Path(__file__).with_name("notice.html")
NOTICES = Path(__file__).with_name("licenses")
LICENSE = Path(__file__).parents[3] / "LICENSE"
LICENSE_TEXT = "LICENSE.txt"
FONT = "pressstart2p.woff2"
IMAGES = ("sprite-ai.webp", "icon-record.webp")
SCRIPTS = (
    TRACKING_SCRIPT,
    "highscore.js",
    "ghost.js",
    "account.js",
    "unsaved_run.js",
    "win_dialog.js",
    "music.js",
    "engagement.js",
    "ranking.js",
    "browse.js",
    "release.js",
    "rating.js",
    "race_hour.js",
    "challenge.js",
    "ticker.js",
    "table.js",
    "clock.js",
    "arrival.js",
)
TITLE_END = "</title>"
TITLE = re.compile(r"<title>.*?</title>", re.DOTALL)
VERSION_DIGITS = 10
COVER = "cover.png"
COVER_FRAMES = 150
COVER_SCALE = 2
ROUTES = RUNS
RECORD_ROUTE = "full.route"
MOVIE_FILE = "movie.route"
FILMSTRIP_FILE = "filmstrip.png"
IDLE = (False,) * 9
MOVE = "PAD"
CONTROL_ORDER = (MOVE, "A", "B", "SELECT", "START")
SHARED_GENRE = 2
# one line in my voice under each cartridge; the long pitch stays for search engines and the game page
HOOK_LENGTH = 36
HOOKS = {
    "comet_courier": "No brakes. Outrun my comet tail.",
    "blinkwisp": "Throw light. Blink. Beat my time.",
    "zenith_rush": "Parry the bullets. Beat my chain.",
    "drumfort": "The guns stay put. Out-turn me.",
    "sumspire": "Eat smaller numbers. Outclimb me.",
    "counterfall": "Flip gravity faster than I do.",
    "cinderhook": "Swing before the fuse burns out.",
    "deepset": "Set mortar steps. Sink past me.",
    "hushbeat": "Steal to the beat. Keep my tempo.",
    "sluicewell": "Stack stone. Open the sluice first.",
    "saltskid": "Drift sideways. Out-sail me.",
    "keytooth": "Doors cost teeth. Spend them well.",
    "embercairn": "Light the cairns before I do.",
    "scarabogey": "Mini golf with a hop. Beat my par.",
    "hailward": "One beam. Guide the boats home.",
    "quilt_night": "Sew by moonlight. Beat my seams.",
    "caromfist": "Punch one crewman. Hit three.",
    "floeporter": "Slide crates home. Think faster.",
    "goose_joust": "Flap, joust, grab the egg first.",
    "fusehop": "Ride the blast past my time.",
    "milkhop": "Pogo the milk. Mind the swans.",
    "tiltknight": "Pinball up the tower. Beat my climb.",
    "windrung": "Ride the right wind. Beat my route.",
    "duskstep": "Noon, midnight, me. Keep up.",
}
LOADING = Template(
    '<span class="loading" role="status" aria-label="Loading $what"><span class="loading-sprite"></span>'
    '<span class="loading-word">Loading<span class="loading-dots" aria-hidden="true"><span>.</span><span>.</span>'
    '<span>.</span></span></span><span class="loading-bar" aria-hidden="true"><span></span></span>'
    '<span class="loading-note">Warming up the boiler…</span></span>'
)
CHIP = Template('<button type="button" data-genre="$word" aria-pressed="false">$label</button>')
CARD = Template("""<a class="card" href="$slug/" data-rank-item="$slug" data-number="$number" data-released="$released"
  data-genres="$genres"
  data-umami-event="Play game" data-umami-event-game="$slug">
  <span class="label"><span class="number">#$number <span class="new" hidden>NEW</span></span>
  <span class="genre">$genre</span></span>
  <span class="screen">
    <img src="$slug/$cover" alt="Title screen of $title" width="512" height="480" $loading decoding="async"></span>
  <h2>$title</h2>
  <p class="hook">$hook</p>
  <div class="hud" data-board="$slug">$waiting</div>
  <span class="play">Press START</span>
</a>""")

MUSIC_ROUND = r"music_{slug}_r\d+"
FIRST_COVER = 'loading="eager" fetchpriority="high"'
LATER_COVER = 'loading="lazy"'
INDEX_CAMPAIGN = "games"

app = typer.Typer()


@dataclass(slots=True, frozen=True)
class Tracking:
    website: str
    host: str

    def tag(self, folder: str, game: str) -> str:
        return (
            f'<script src="{folder}{TRACKING_SCRIPT}" data-website="{self.website}" data-host="{self.host}"'
            f' data-tracker="{UMAMI_URL}" data-game="{game}"></script>'
        )


SITE_TRACKING = Tracking("5a373581-adde-48eb-a9d1-dd4955f108a7", "games.retrospeedlab.com")


def music_round(slug: str) -> str | None:
    pattern = MUSIC_ROUND.format(slug=re.escape(slug))
    rounds = [name for name in EXPERIMENTS if re.fullmatch(pattern, name)]
    if len(rounds) > 1:
        raise ValueError(f"{slug} runs {len(rounds)} music rounds at once: {', '.join(rounds)}")
    return rounds[0] if rounds else None


def checked_controls(game: CollectionGame) -> CollectionGame:
    unknown = set(game.controls) - set(CONTROL_ORDER)
    if unknown:
        raise ValueError(f"{game.slug} lists unknown controls {sorted(unknown)}, not {CONTROL_ORDER}")
    return game


def site_games() -> list[CollectionGame]:
    games = load_collection(GAMES_COLLECTION).games
    return sorted((checked_controls(game) for game in games), key=lambda game: game.number)


def labels(control: str) -> tuple[tuple[str, ...], str]:
    if control == MOVE:
        return MOVE_KEYS, MOVE_PAD
    return CONTROLS[control].keys, CONTROLS[control].pad


def game_controls(game: CollectionGame) -> list[tuple[tuple[str, ...], str, str]]:
    listed = [control for control in CONTROL_ORDER if control in game.controls]
    return [(*labels(control), html.escape(game.controls[control])) for control in listed]


def key_caps(keys: tuple[str, ...]) -> str:
    return " ".join(f"<kbd>{html.escape(key)}</kbd>" for key in keys)


def genre_words(game: CollectionGame) -> set[str]:
    return set(game.genre.lower().split())


def genre_chips(games: list[CollectionGame]) -> str:
    counts = Counter(word for game in games for word in genre_words(game))
    shared = sorted((word for word in counts if counts[word] >= SHARED_GENRE), key=lambda word: (-counts[word], word))
    return "\n".join(CHIP.substitute(word=html.escape(word), label=html.escape(word.capitalize())) for word in shared)


def card_fields(game: CollectionGame) -> dict[str, str]:
    fields = {
        name: html.escape(str(value)) for name, value in msgspec.structs.asdict(game).items() if name != "controls"
    }
    return {**fields, "cover": COVER}


def card(game: CollectionGame, loading: str) -> str:
    genres = html.escape(" ".join(sorted(genre_words(game))))
    waiting = LOADING.substitute(what=f"the record of {html.escape(game.title)}")
    hook = html.escape(HOOKS[game.slug])
    return CARD.substitute(card_fields(game), genres=genres, loading=loading, hook=hook, waiting=waiting)


def panel(game: CollectionGame, home: str) -> str:
    rows = "\n".join(
        f"<dt>{key_caps(keys)} <span>{html.escape(pad)}</span></dt><dd>{meaning}</dd>"
        for keys, pad, meaning in game_controls(game)
    )
    template = Template(PANEL_TEMPLATE.read_text(encoding="utf-8"))
    pause, mute, restart = key_caps((PAUSE_LABEL,)), key_caps((MUTE_LABEL,)), key_caps((RESTART_LABEL,))
    return template.substitute(
        title=html.escape(game.title), rows=rows, pause=pause, mute=mute, restart=restart, home=home
    )


def highscore(game: CollectionGame) -> str:
    template = Template(HIGHSCORE_TEMPLATE.read_text(encoding="utf-8"))
    found = music_round(game.slug)
    return template.substitute(
        slug=game.slug,
        title=html.escape(game.title),
        restart=key_caps((RESTART_LABEL,)),
        round="" if found is None else found,
        record=html.escape(seo.www_link(f"/games/{game.slug}", f"game-{game.slug}", "highscore")),
        loading=LOADING.substitute(what="the highscore"),
    )


def rating(game: CollectionGame) -> str:
    return Template(RATING_TEMPLATE.read_text(encoding="utf-8")).substitute(
        slug=game.slug, title=html.escape(game.title)
    )


def controls() -> str:
    buttons = [(CONTROLS[button].keys, button) for button in CONTROL_ORDER if button != MOVE]
    rows = [
        (MOVE_KEYS, "move"),
        *buttons,
        ((PAUSE_LABEL,), "pause"),
        ((MUTE_LABEL,), "music"),
        ((RESTART_LABEL,), "restart"),
    ]
    return " · ".join(f"<span>{key_caps(keys)} {meaning}</span>" for keys, meaning in rows)


def notice() -> str:
    return NOTICE_TEMPLATE.read_text(encoding="utf-8").strip()


def copy_notices(output: Path) -> None:
    shutil.copytree(NOTICES, output / NOTICES.name)
    shutil.copyfile(LICENSE, output / NOTICES.name / LICENSE_TEXT)


def inserted(page: Path, addition: str) -> None:
    html_page = page.read_text(encoding="utf-8")
    if TITLE_END not in html_page:
        raise ValueError(f"{page} has no {TITLE_END} to put the additions after")
    page.write_text(html_page.replace(TITLE_END, f"{TITLE_END}\n{addition}", 1), encoding="utf-8")


def retitled(page: Path, head: str) -> None:
    html_page = page.read_text(encoding="utf-8")
    if TITLE.search(html_page) is None:
        raise ValueError(f"{page} has no title to replace with the page head")
    page.write_text(TITLE.sub(lambda _: head, html_page, count=1), encoding="utf-8")


def www_links() -> dict[str, str]:
    places = {"account": "/me", "nav": "/", "privacy": "/privacy"}
    return {f"www_{place}": html.escape(seo.www_link(path, INDEX_CAMPAIGN, place)) for place, path in places.items()}


def index(games: list[CollectionGame]) -> str:
    page = Template(PAGE_TEMPLATE.read_text(encoding="utf-8"))
    cards = "\n".join(card(game, FIRST_COVER if order == 0 else LATER_COVER) for order, game in enumerate(games))
    tracking = SITE_TRACKING.tag("", "")
    return page.substitute(
        www_links(),
        head=seo.index_head(games),
        cards=cards,
        controls=controls(),
        chips=genre_chips(games),
        notice=notice(),
        tracking=tracking,
    )


@app.command()
def cover(slug: str, output: Path) -> None:
    output = output.resolve()
    module = cartridge(slug)
    HEADLESS.stage(slug, module)
    *_, ram = frames(module, False, repeat(IDLE, COVER_FRAMES))
    module.draw(ram)
    save_png(output, COVER_SCALE)


def cut(route: Route, frames: int) -> Route:
    steps: list[tuple[str, int]] = []
    for names, count in route:
        if frames <= 0:
            break
        steps.append((names, min(count, frames)))
        frames -= count
    return tuple(steps)


def record_movie(slug: str) -> str:
    route = load_route(ROUTES / slug / RECORD_ROUTE)
    won = won_at(cartridge(slug), bytes(packed(buttons) for buttons in route_frames(route)))
    if won is None:
        raise ValueError(f"{slug}'s {RECORD_ROUTE} does not win the current version")
    return format_route(cut(route, won))


def build_games(output: Path, games: list[CollectionGame], additions: Callable[[CollectionGame], str]) -> None:
    launcher = install_launcher(output / LAUNCHER).relative_to(output).as_posix()
    for game in games:
        page = build_web(
            GAMES_COLLECTION, cartridge_name(GAMES_COLLECTION, game.slug), output / game.slug, f"../{launcher}"
        )
        inserted(page, additions(game))
        command = [
            sys.executable,
            "-m",
            "retrospeedlab.arcade.site",
            "cover",
            game.slug,
            str(output / game.slug / COVER),
        ]
        subprocess.run(command, check=True)
        route = ROUTES / game.slug / RECORD_ROUTE
        (output / game.slug / MOVIE_FILE).write_text(record_movie(game.slug), encoding="utf-8")
        filmstrip = [sys.executable, "-m", "retrospeedlab.arcade.preview", "filmstrip", game.slug, str(route)]
        subprocess.run([*filmstrip, str(output / game.slug / FILMSTRIP_FILE)], check=True)


def scripts_version() -> str:
    digest = hashlib.sha256()
    for script in SCRIPTS:
        digest.update(Path(__file__).with_name(script).read_bytes())
    return digest.hexdigest()[:VERSION_DIGITS]


# browsers cache a module by its URL, so every script URL names the scripts' version and a new site never mixes files
def versioned(text: str, version: str) -> str:
    names = "|".join(re.escape(script) for script in SCRIPTS)
    return re.sub(rf"(['\"])((?:\.{{1,2}}/|/)?)({names})(['\"])", rf"\1\2\3?v={version}\4", text)


def version_scripts(output: Path) -> None:
    version = scripts_version()
    for file in [*output.glob("*.html"), *output.glob("*/index.html"), *(output / script for script in SCRIPTS)]:
        file.write_text(versioned(file.read_text(encoding="utf-8"), version), encoding="utf-8")


@app.command()
def build(output: Path) -> None:
    games = site_games()
    build_games(
        output,
        games,
        lambda game: f"{SITE_TRACKING.tag(HOME, game.slug)}{rating(game)}{panel(game, HOME)}{highscore(game)}",
    )
    for game in games:
        retitled(output / game.slug / PAGE, seo.game_head(game))
    (output / "index.html").write_text(index(games), encoding="utf-8")
    (output / "robots.txt").write_text(seo.robots(), encoding="utf-8")
    (output / "sitemap.xml").write_text(seo.sitemap(games), encoding="utf-8")
    (output / "llms.txt").write_text(seo.llms(games), encoding="utf-8")
    for file in (*SCRIPTS, FONT, *IMAGES):
        shutil.copyfile(Path(__file__).with_name(file), output / file)
    version_scripts(output)
    copy_notices(output)
    logger.info(f"Built {len(games)} games into {output}")


if __name__ == "__main__":
    app()
