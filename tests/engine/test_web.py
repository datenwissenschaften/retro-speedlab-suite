import ast
import hashlib
import json
import zipfile
from pathlib import Path

from retrospeedlab.engine.collection import DEMO_COLLECTION
from retrospeedlab.engine.web import BROWSER_RUNTIME, ENGINE, build_web
from tests.engine.test_console import DEMO


def test_a_cartridge_builds_into_a_page_the_browser_plays(tmp_path: Path):
    page = build_web(DEMO_COLLECTION, DEMO, tmp_path / "web", "../pyxel/pyxel.js")
    manifest = json.loads((tmp_path / "web" / "manifest.json").read_text())
    with zipfile.ZipFile(tmp_path / "web" / manifest["app"]) as app:
        names = app.namelist()
    assert '<script src="../pyxel/pyxel.js"></script>' in page.read_text()
    assert manifest["app"] == f"game-{manifest['sha256'][:10]}.pyxapp"
    assert f'<pyxel-play name="{manifest["app"]}" gamepad="enabled" packages="numpy">' in page.read_text()
    assert (
        manifest["title"] == "Walk"
        and manifest["version"] == "1.0.0"
        and manifest["keys"]["B"] == "Z/Y/J"
        and manifest["keys"]["START"] == "Enter"
        and manifest["verifier"] == "retrospeedlab.engine.verify"
        and manifest["sha256"] == hashlib.sha256((tmp_path / "web" / manifest["app"]).read_bytes()).hexdigest()
    )
    bundled = {"game/main.py", "game/retrospeedlab/engine/player.py", "game/retrospeedlab/engine/verify.py"}
    assert bundled | {"game/retrospeedlab/engine/demo/walk/cartridge.py"} <= set(names)


def test_the_browser_build_brings_the_collection_shared_package(tmp_path: Path):
    collection = tmp_path / "cabinet"
    (collection / "stroll").mkdir(parents=True)
    (collection / "shared").mkdir()
    for package in (".", "stroll", "shared"):
        (collection / package / "__init__.py").write_text("")
    (collection / "shared" / "colors.py").write_text("SKY = 1\n")
    walk = (DEMO_COLLECTION / "walk" / "cartridge.py").read_text()
    (collection / "stroll" / "cartridge.py").write_text(f"from cabinet.shared.colors import SKY as BLUE\n{walk}")
    build_web(collection, "cabinet.stroll.cartridge", tmp_path / "web", "../pyxel/pyxel.js")
    manifest = json.loads((tmp_path / "web" / "manifest.json").read_text())
    with zipfile.ZipFile(tmp_path / "web" / manifest["app"]) as app:
        assert "game/cabinet/shared/colors.py" in app.namelist()


def test_the_browser_bundle_carries_every_engine_module_its_modules_import() -> None:
    imported = {
        node.module.removeprefix("retrospeedlab.engine.") + ".py"
        for name in BROWSER_RUNTIME
        for node in ast.walk(ast.parse((ENGINE / name).read_text(encoding="utf-8")))
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("retrospeedlab.engine.")
    }
    assert imported <= set(BROWSER_RUNTIME)
