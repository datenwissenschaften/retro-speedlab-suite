from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base

PROVIDER_LENGTH = 32


class OAuthToken(Base):
    __tablename__ = "oauth_tokens"

    provider: Mapped[str] = mapped_column(String(PROVIDER_LENGTH), primary_key=True)
    refresh_token: Mapped[str] = mapped_column(Text)
