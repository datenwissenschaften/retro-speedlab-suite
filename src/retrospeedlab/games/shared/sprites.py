import pyxel

HEX_DIGITS = "0123456789abcdef"


def hex_rows(rows: tuple[str, ...], legend: dict[str, int]) -> list[str]:
    widths = {len(row) for row in rows}
    if len(widths) != 1:
        raise ValueError(f"Sprite rows differ in width: {sorted(widths)}")
    return ["".join(HEX_DIGITS[legend[pixel]] for pixel in row) for row in rows]


def stamp(bank: int, x: int, y: int, rows: tuple[str, ...], legend: dict[str, int]) -> None:
    pyxel.images[bank].set(x, y, hex_rows(rows, legend))


def scaled(rows: tuple[str, ...], factor: int) -> tuple[str, ...]:
    wide = tuple("".join(pixel * factor for pixel in row) for row in rows)
    return tuple(row for row in wide for _ in range(factor))
