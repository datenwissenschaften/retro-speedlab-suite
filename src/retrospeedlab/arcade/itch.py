import html
import shutil
from pathlib import Path
from string import Template

import typer
from loguru import logger

from retrospeedlab.addresses import GAMES_URL, TWITCH_CHANNEL, UMAMI_URL, WWW_URL
from retrospeedlab.arcade.site import (
    CONTROL_ORDER,
    LAUNCHER,
    TRACKING_SCRIPT,
    Tracking,
    build_games,
    card_fields,
    controls,
    copy_notices,
    inserted,
    notice,
    panel,
    site_games,
)
from retrospeedlab.engine.browser import UNLOCKED, UNLOCKED_KEY
from retrospeedlab.engine.collection import CollectionGame
from retrospeedlab.engine.launcher import PYODIDE
from retrospeedlab.utm import utm_link

PAGE_TEMPLATE = Path(__file__).with_name("itch.html")
BAR_TEMPLATE = Path(__file__).with_name("itch_bar.html")
# itch.io has no API for a project's description, so the owner pastes this text
DESCRIPTION_TEMPLATE = Path(__file__).with_name("itch_page.html")
DISCORD_URL = "https://discord.gg/TBUnsMm5d4"
HOME = "../index.html"
GAME_FOLDER = "../"
UTM_SOURCE = "itch"
UTM_CAMPAIGN = "pack"
ITCH_TRACKING = Tracking("9f79bbcd-8016-43c5-958a-589d149354b5", ".itch.zone")
POLICY = (
    f"default-src 'self'; script-src 'self' 'unsafe-eval' {UMAMI_URL}; style-src 'self' 'unsafe-inline';"
    f" img-src 'self' data:; connect-src 'self' {UMAMI_URL}; base-uri 'self'; form-action 'none'; object-src 'none'"
)
POLICY_TAG = f'<meta http-equiv="Content-Security-Policy" content="{POLICY}">'
PYODIDE_LOADER = "pyodide.js"
PYODIDE_MODULE, PYODIDE_MODULE_AS_JS = "pyodide.asm.mjs", "pyodide.asm.js"
MENU_ASSETS = (
    Path(__file__).with_name(TRACKING_SCRIPT),
    Path(__file__).with_name("menu.js"),
    Path(__file__).with_name("silkscreen.ttf"),
)
TILE = Template("""<a class="tile" href="$slug/index.html" data-slug="$slug" data-unlock="$unlock"
  aria-label="RetroSpeedLab24 #$number $title">
  <img src="$slug/$cover" alt="" width="512" height="480"><span class="pixel">$label</span>
</a>""")
DETAIL = Template("""<section class="detail" hidden>
  <img src="$slug/$cover" alt="Title screen of $title" width="512" height="480">
  <p class="pixel meta">#$label · $genre · v$version</p>
  <h2 class="pixel">$title</h2>
  <p class="pitch">$pitch</p>
  <dl>$controls</dl>
  <a class="play pixel" href="$slug/index.html" data-slug="$slug">Play <span>A · Enter · click</span></a>
  <a class="race" href="$race" target="_blank" rel="noopener">
    Race the AI on games.retrospeedlab.com</a>
</section>""")

app = typer.Typer()


def pack_link(url: str, place: str) -> str:
    return html.escape(utm_link(url, UTM_SOURCE, UTM_CAMPAIGN, place))


def race_link(game: CollectionGame, place: str) -> str:
    return pack_link(f"{GAMES_URL}/{game.slug}/", f"{place}:{game.slug}")


def bar(game: CollectionGame) -> str:
    return Template(BAR_TEMPLATE.read_text(encoding="utf-8")).substitute(home=HOME, race=race_link(game, "bar"))


def menu_fields(game: CollectionGame) -> dict[str, str]:
    rows = "".join(
        f'<dt class="pixel">{button}</dt><dd>{html.escape(game.controls[button])}</dd>'
        for button in CONTROL_ORDER
        if button in game.controls
    )
    unlock = UNLOCKED_KEY.format(slug=game.slug)
    race = race_link(game, "menu")
    return {**card_fields(game), "label": f"{game.number:02d}", "unlock": unlock, "controls": rows, "race": race}


def index(games: list[CollectionGame]) -> str:
    fields = [menu_fields(game) for game in games]
    tiles = "\n".join(TILE.substitute(game) for game in fields)
    details = "\n".join(DETAIL.substitute(game) for game in fields)
    page = Template(PAGE_TEMPLATE.read_text(encoding="utf-8"))
    www = pack_link(WWW_URL, "menu")
    return page.substitute(
        tiles=tiles, details=details, unlocked=UNLOCKED, controls=controls(), notice=notice(), www=www
    )


def served_as_javascript(launcher: Path) -> None:
    pyodide = launcher / PYODIDE
    loader = pyodide / PYODIDE_LOADER
    script = loader.read_text(encoding="utf-8")
    if script.count(PYODIDE_MODULE) != 1:
        raise ValueError(f"{loader} names {PYODIDE_MODULE} {script.count(PYODIDE_MODULE)} times, not once")
    loader.write_text(script.replace(PYODIDE_MODULE, PYODIDE_MODULE_AS_JS), encoding="utf-8")
    (pyodide / PYODIDE_MODULE).rename(pyodide / PYODIDE_MODULE_AS_JS)


@app.command()
def notes() -> None:
    typer.echo("\n".join(f"{game.title} {game.version}" for game in site_games()))


def page(games: list[CollectionGame]) -> str:
    names = " · ".join(f"{html.escape(game.title)} ({html.escape(game.genre.lower())})" for game in games)
    return Template(DESCRIPTION_TEMPLATE.read_text(encoding="utf-8")).substitute(
        twitch=f"https://www.twitch.tv/{TWITCH_CHANNEL}",
        race=pack_link(f"{GAMES_URL}/", "page"),
        www=pack_link(WWW_URL, "page"),
        discord=DISCORD_URL,
        games=names,
    )


@app.command()
def description() -> None:
    typer.echo(page(site_games()))


@app.command()
def build(output: Path) -> None:
    games = site_games()
    tracking = ITCH_TRACKING.tag
    build_games(
        output, games, lambda game: f"{POLICY_TAG}{tracking(GAME_FOLDER, game.slug)}{panel(game, HOME)}{bar(game)}"
    )
    served_as_javascript(output / LAUNCHER)
    for asset in MENU_ASSETS:
        shutil.copyfile(asset, output / asset.name)
    page = output / "index.html"
    page.write_text(index(games), encoding="utf-8")
    inserted(page, f"{POLICY_TAG}{tracking('', '')}")
    copy_notices(output)
    logger.info(f"Built the itch.io pack of {len(games)} games into {output}")


if __name__ == "__main__":
    app()
