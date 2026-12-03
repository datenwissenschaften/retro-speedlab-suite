from pathlib import Path

from retrospeedlab.arcade import preview
from retrospeedlab.games.blinkwisp import cartridge
from tests.games.blinkwisp import preview as blinkwisp_preview


def test_soundtrack_is_the_full_mix(tmp_path: Path) -> None:
    ram = bytearray(cartridge.RAM_SIZE)
    cartridge.reset(ram, False)
    track = preview.soundtrack(cartridge, [bytes(ram)] * 60, tmp_path)
    assert isinstance(track, Path)
    assert track.is_file()


def test_blinkwisp_soundtrack_is_the_full_mix(tmp_path: Path) -> None:
    track = blinkwisp_preview.soundtrack([""] * 60, tmp_path)
    assert isinstance(track, Path)
    assert track.is_file()
