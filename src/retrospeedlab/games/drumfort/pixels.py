Rows = tuple[str, ...]


def swapped(rows: Rows, mapping: dict[str, str]) -> Rows:
    return tuple("".join(mapping[pixel] if pixel in mapping else pixel for pixel in row) for row in rows)


def nudged(rows: Rows, first: int, last: int, shift: int) -> Rows:
    return tuple(row[shift:] + "." * shift if first <= index <= last else row for index, row in enumerate(rows))


def replaced(rows: Rows, first: int, new: Rows) -> Rows:
    return rows[:first] + new + rows[first + len(new) :]


def framed(width: int, rows: Rows) -> Rows:
    wide = [row for row in rows if len(row) > width]
    if wide:
        raise ValueError(f"Sprite rows {wide} are wider than {width} pixels")
    return tuple(row.ljust(width, ".") for row in rows)
