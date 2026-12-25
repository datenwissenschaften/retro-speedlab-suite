from retrospeedlab.games.blinkwisp import cartridge


def test_every_sprite_has_a_frame() -> None:
    assert all(width > 0 and height > 0 for _, _, _, width, height in cartridge.SPRITES.values())
