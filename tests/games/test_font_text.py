import ast
from pathlib import Path

from retrospeedlab.engine.collection import GAMES_COLLECTION
from retrospeedlab.games.shared.font import GLYPHS

WRITERS = {"write", "write_centered", "write_shadowed"}


def missing_glyphs(path: Path) -> list[str]:
    missing: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in WRITERS):
            continue
        for constant in (part for argument in node.args for part in ast.walk(argument)):
            if isinstance(constant, ast.Constant) and isinstance(constant.value, str):
                missing += [
                    f"{path}:{node.lineno} {character!r}"
                    for character in constant.value
                    if character not in GLYPHS and character.upper() not in GLYPHS
                ]
    return missing


def test_every_written_literal_has_glyphs() -> None:
    assert [line for path in sorted(GAMES_COLLECTION.rglob("*.py")) for line in missing_glyphs(path)] == []
