import pyxel


def apply_palette(colors: tuple[int, ...]) -> None:
    pyxel.colors[:] = list(colors)
