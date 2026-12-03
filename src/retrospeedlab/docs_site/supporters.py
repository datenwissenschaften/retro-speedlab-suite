from datetime import datetime

from retrospeedlab.docs_site.cells import Cell, Table, Tile, text
from retrospeedlab.docs_site.labels import NOT_YET, age_label, count_label
from retrospeedlab.docs_site.payloads import Supporters

MONTHLY = "Subscription"


def deed(kind: str) -> str:
    return "became a monthly supporter" if kind == MONTHLY else "bought the lab a coffee"


def supporters_tile(supporters: Supporters) -> Tile:
    detail = "payments so far" if supporters.payments else "be the first supporter"
    return Tile("Ko-fi support", count_label(supporters.payments), detail)


def supporters_table(supporters: Supporters, now: datetime) -> Table:
    rows: list[list[Cell]] = [
        [
            supporter.name,
            deed(supporter.kind),
            age_label(supporter.at, now),
            NOT_YET if supporter.message is None else supporter.message,
        ]
        for supporter in supporters.supporters
    ]
    return Table(
        [text("Supporter"), text("What"), text("When"), text("Message")],
        rows,
        "No public supporter yet.",
        None,
        "Names and messages show only for supporters who made them public.",
    )
