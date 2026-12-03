import base64
import io
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from retrospeedlab.search.knowledge import Player, load_knowledge
from retrospeedlab.search.settings import load_config
from retrospeedlab.search.speedrun import learned
from retrospeedlab.search.speedrun.learned import learned_of, rendered_sprites, sprites_dir
from tests.search.fakes import write_config


def no_sprites(collection: Path, name: str) -> dict[str, bytes]:
    return {"never": b""}


def test_the_game_sprites_render_once_per_version_and_are_published_as_named_pngs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    settings = load_config(write_config(tmp_path))

    first = rendered_sprites(settings)
    monkeypatch.setattr(learned, "sprite_images", no_sprites)
    again = learned_of(settings, tmp_path)

    assert first == rendered_sprites(settings)
    assert sprites_dir(settings) == tmp_path / "cache" / "sprites" / "1.0.0"
    assert [(sprite["signature"], sprite["name"]) for sprite in again.sprites] == [("dot", "dot")]
    dot = np.asarray(Image.open(io.BytesIO(base64.b64decode(again.sprites[0]["png"]))))
    assert dot.shape == (4, 4, 4) and dot[0, 0, 3] == 0 and dot[1, 1, 3] == 255
    assert again.fields()["sprites"] == again.sprites and again.fields()["knowledge"]["player"] is None


def test_knowledge_names_a_sprite_for_the_player_and_a_malformed_file_stops_the_run(tmp_path: Path):
    path = tmp_path / "knowledge.yaml"
    player = "{name: Dot, text: The dot., sprite: dot}"
    path.write_text(f"{{mechanics: [], player: {player}, enemies: [], powerups: [], levels: [], ram: []}}")
    assert load_knowledge(path).player == Player("Dot", "The dot.", "dot")
    path.write_text("{mechanics: []}")
    with pytest.raises(RuntimeError, match="not valid game knowledge"):
        load_knowledge(path)
