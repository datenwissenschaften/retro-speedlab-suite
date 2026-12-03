Rows = tuple[str, ...]


def mirrored(half: Rows) -> Rows:
    return tuple(row + row[::-1] for row in half)


def swapped(rows: Rows, mapping: dict[str, str]) -> Rows:
    return tuple("".join(mapping[pixel] if pixel in mapping else pixel for pixel in row) for row in rows)


def padded(rows: Rows, width: int, height: int) -> Rows:
    left = (width - len(rows[0])) // 2
    top = (height - len(rows)) // 2
    blank = "." * width
    body = tuple(("." * left + row).ljust(width, ".") for row in rows)
    return (blank,) * top + body + (blank,) * (height - top - len(rows))


def flipped(rows: Rows) -> Rows:
    return tuple(reversed(rows))
