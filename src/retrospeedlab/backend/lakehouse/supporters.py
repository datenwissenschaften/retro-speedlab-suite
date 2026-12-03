from datetime import datetime

from pydantic import BaseModel

from ..kofi.payment import KOFI_KINDS
from ..kofi.thanks import COFFEE
from .lake import DONATIONS, SUPPORTER_COUNTS, Row, models, rows

SHOWN = 20


class Supporter(BaseModel):
    name: str
    message: str | None
    kind: str
    at: datetime


class Supporters(BaseModel):
    payments: int
    supporters: list[Supporter]


def thanked(row: Row) -> bool:
    return row["name"] is not None and row["kind"] in KOFI_KINDS and (row["kind"] in COFFEE or row["first_payment"])


def supporters() -> Supporters:
    named = sorted(filter(thanked, rows(DONATIONS)), key=lambda row: row["at"], reverse=True)[:SHOWN]
    payments = sum(row["payments"] for row in rows(SUPPORTER_COUNTS) if row["kind"] in KOFI_KINDS)
    return Supporters(payments=payments, supporters=models(Supporter, named))
