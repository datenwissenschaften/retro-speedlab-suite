import hashlib
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pyxel

from retrospeedlab.engine.cartridge import Cartridge, load_cartridge
from retrospeedlab.engine.player import CONTROLS
from retrospeedlab.engine.sources import cartridge_files, import_root

ENGINE = Path(__file__).parent
BROWSER_RUNTIME = (
    "__init__.py",
    "cartridge.py",
    "sources.py",
    "stage.py",
    "pad.py",
    "player.py",
    "music.py",
    "ghost.py",
    "overlay.py",
    "browser.py",
    "verify.py",
)
APP = "game"
APP_DIGITS = 10
STARTUP = "main.py"
PAGE = "index.html"
MANIFEST = "manifest.json"
VERIFIER = "retrospeedlab.engine.verify"
BROWSER_PACKAGES = "numpy"
STARTUP_SCRIPT = """from pathlib import Path

from retrospeedlab.engine.browser import BrowserPage
from retrospeedlab.engine.player import play

play(Path(__file__).parent / {collection!r}, {name!r}, BrowserPage())
"""


def app_files(collection: Path, name: str) -> dict[str, Path]:
    engine = ENGINE.relative_to(import_root(ENGINE)).as_posix()
    runtime = {f"{engine}/{file}": ENGINE / file for file in BROWSER_RUNTIME}
    return {**runtime, **cartridge_files(collection, name)}


def packaged_app(collection: Path, name: str, directory: Path) -> Path:
    app = directory / APP
    for relative, source in app_files(collection, name).items():
        target = app / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    relative = collection.resolve().relative_to(import_root(collection)).as_posix()
    (app / STARTUP).write_text(STARTUP_SCRIPT.format(collection=relative, name=name), encoding="utf-8")
    command = [sys.executable, "-m", "pyxel", "package", str(app), str(app / STARTUP)]
    subprocess.run(command, cwd=directory, check=True, capture_output=True, text=True)
    return directory / f"{APP}{pyxel.APP_FILE_EXTENSION}"


def page(title: str, app: Path, launcher: str) -> str:
    return "\n".join(
        [
            "<!doctype html>",
            '<html lang="en">',
            '<meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            f"<title>{html.escape(title)}</title>",
            f'<script src="{html.escape(launcher)}"></script>',
            f'<pyxel-play name="{html.escape(app.name)}" gamepad="enabled" packages="{BROWSER_PACKAGES}"></pyxel-play>',
            "",
        ]
    )


def manifest(name: str, cartridge: Cartridge, app: Path) -> dict[str, object]:
    return {
        "title": cartridge.TITLE,
        "version": cartridge.VERSION,
        "cartridge": name,
        "app": app.name,
        "sha256": hashlib.sha256(app.read_bytes()).hexdigest(),
        "page": PAGE,
        "pyxel": pyxel.VERSION,
        "verifier": VERIFIER,
        "keys": {button: "/".join(control.keys) for button, control in CONTROLS.items()},
    }


def build_web(collection: Path, name: str, output: Path, launcher: str) -> Path:
    cartridge = load_cartridge(collection, name)
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as directory:
        packaged = packaged_app(collection, name, Path(directory))
        # browsers cache the bundle by its URL, so each build's bundle has its own name
        digest = hashlib.sha256(packaged.read_bytes()).hexdigest()[:APP_DIGITS]
        app = output / f"{APP}-{digest}{pyxel.APP_FILE_EXTENSION}"
        shutil.move(packaged, app)
    (output / PAGE).write_text(page(cartridge.TITLE, app, launcher), encoding="utf-8")
    (output / MANIFEST).write_text(json.dumps(manifest(name, cartridge, app), indent=2), encoding="utf-8")
    return output / PAGE
