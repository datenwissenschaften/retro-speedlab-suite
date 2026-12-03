from datetime import datetime
from decimal import Decimal
from typing import Literal, get_args

from pydantic import AwareDatetime, BaseModel, ConfigDict
from sqlalchemy import DateTime, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base

TEST_TRANSACTION = "00000000-1111-2222-3333-444444444444"
ID_LENGTH = 100
NAME_LENGTH = 200
KIND_LENGTH = 32
CURRENCY_LENGTH = 8

Kind = Literal["Donation", "Tip", "Subscription", "Commission", "Shop Order"]
KOFI_KINDS = frozenset(get_args(Kind))
TWITCH_BITS = "Twitch Bits"
TWITCH_SUB = "Twitch Sub"
TWITCH_GIFT = "Twitch Gift"


class Payment(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    verification_token: str
    message_id: str
    timestamp: AwareDatetime
    type: Kind
    is_public: bool
    from_name: str
    message: str | None
    amount: Decimal
    currency: str
    kofi_transaction_id: str
    is_subscription_payment: bool
    is_first_subscription_payment: bool
    tier_name: str | None

    @property
    def test(self) -> bool:
        return self.kofi_transaction_id == TEST_TRANSACTION


class Donation(Base):
    __tablename__ = "kofi_donations"

    message_id: Mapped[str] = mapped_column(String(ID_LENGTH), primary_key=True)
    transaction_id: Mapped[str] = mapped_column(String(ID_LENGTH), unique=True)
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    kind: Mapped[str] = mapped_column(String(KIND_LENGTH))
    public: Mapped[bool]
    name: Mapped[str | None] = mapped_column(String(NAME_LENGTH))
    message: Mapped[str | None] = mapped_column(Text)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(CURRENCY_LENGTH))
    subscription_payment: Mapped[bool]
    first_payment: Mapped[bool]
    tier: Mapped[str | None] = mapped_column(String(NAME_LENGTH))


def donation(payment: Payment) -> Donation:
    return Donation(
        message_id=payment.message_id,
        transaction_id=payment.kofi_transaction_id,
        at=payment.timestamp,
        kind=payment.type,
        public=payment.is_public,
        name=payment.from_name[:NAME_LENGTH] if payment.is_public else None,
        message=payment.message if payment.is_public else None,
        amount=payment.amount,
        currency=payment.currency,
        subscription_payment=payment.is_subscription_payment,
        first_payment=payment.is_first_subscription_payment,
        tier=payment.tier_name,
    )
