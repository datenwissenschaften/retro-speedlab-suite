from sqlalchemy.orm import Session

from ..database import engine
from .token import OAuthToken


def stored_refresh_token(provider: str) -> str:
    with Session(engine) as session:
        token = session.get(OAuthToken, provider)
    if token is None:
        raise LookupError(f"{provider} holds no refresh token: POST /{provider}/connect with the stream key")
    return token.refresh_token


def store_refresh_token(provider: str, refresh_token: str) -> None:
    with Session(engine) as session:
        token = session.get(OAuthToken, provider)
        if token is None:
            token = OAuthToken(provider=provider)
            session.add(token)
        token.refresh_token = refresh_token
        session.commit()


def seed_refresh_token(provider: str, refresh_token: str) -> None:
    with Session(engine) as session:
        seeded = session.get(OAuthToken, provider) is not None
    if not seeded:
        store_refresh_token(provider, refresh_token)
