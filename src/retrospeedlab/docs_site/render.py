from datetime import datetime
from html import escape

from retrospeedlab.docs_site.cells import Bar, Cell, Column, Pill, Table, Tile
from retrospeedlab.docs_site.labels import PERCENT, fixed
from retrospeedlab.docs_site.stack import IssueCounts, LiveGroup

RESTING = "These numbers are resting right now; they come back with the API."
TILE_RESTING = "Back with the API"
READ_AT_FORMAT = "%Y-%m-%d %H:%M UTC"


def quiet(message: str) -> str:
    return f'<p class="live-quiet">{escape(message)}</p>'


def cell_html(cell: Cell) -> str:
    if isinstance(cell, str):
        return escape(cell)
    if isinstance(cell, Pill):
        return f'<span class="live-pill {cell.tone}">{escape(cell.text)}</span>'
    return bar_html(cell)


def bar_html(cell: Bar) -> str:
    fill = f'<span class="live-bar-fill" style="width: {fixed(cell.share * PERCENT, 1)}%"></span>'
    track = f'<span class="live-bar-track" aria-hidden="true">{fill}</span>'
    return f'<span class="live-bar">{track}{escape(cell.text)}</span>'


def numeric(flag: bool) -> str:
    return ' class="numeric"' if flag else ""


def row_html(columns: list[Column], row: list[Cell]) -> str:
    cells = "".join(
        f"<td{numeric(column.numeric)}>{cell_html(cell)}</td>" for column, cell in zip(columns, row, strict=True)
    )
    return f"<tr>{cells}</tr>"


def grid_html(table: Table) -> str:
    head = "".join(f"<th{numeric(column.numeric)}>{escape(column.label)}</th>" for column in table.columns)
    body = "".join(row_html(table.columns, row) for row in table.rows)
    return f'<div class="live-scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def table_html(table: Table) -> str:
    takeaway = "" if table.takeaway is None else f'<p class="live-takeaway">{escape(table.takeaway)}</p>'
    grid = grid_html(table) if table.rows else quiet(table.empty)
    note = "" if table.note is None else quiet(table.note)
    return f'<div class="live">{takeaway}{grid}{note}</div>'


def tile_html(tile: Tile | None) -> str:
    if tile is None:
        return f'<div class="live-tile"><p class="live-tile-detail">{TILE_RESTING}</p></div>'
    return (
        f'<div class="live-tile"><p class="live-tile-label">{escape(tile.label)}</p>'
        f'<p class="live-tile-value">{escape(tile.value)}</p>'
        f'<p class="live-tile-detail">{escape(tile.detail)}</p></div>'
    )


def tiles_html(tiles: list[Tile | None], read_at: datetime) -> str:
    grid = f'<div class="live-tiles">{"".join(tile_html(tile) for tile in tiles)}</div>'
    return grid + quiet(f"Read from the API at {read_at.strftime(READ_AT_FORMAT)}.")


def stack_html(module: str, issues: IssueCounts | None, groups: list[LiveGroup]) -> str:
    counts = "" if issues is None else f": {issues.open} open and {issues.resolved} resolved Bugsink issues"
    lines = [f"<p><code>{escape(module)}</code>{counts}</p>"]
    for group in groups:
        rows = "".join(
            f"<tr><td>{escape(row.label)}</td><td>{escape(row.value)}</td><td>{escape(row.window)}</td></tr>"
            for row in group.rows
        )
        lines += ["", f"### {group.title}", "", f"<table><tbody>{rows}</tbody></table>"]
    return "\n".join(lines)
