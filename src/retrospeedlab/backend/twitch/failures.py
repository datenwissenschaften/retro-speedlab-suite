import httpx
from sqlalchemy.exc import SQLAlchemyError
from websockets.exceptions import WebSocketException

DOWN = (SQLAlchemyError, OSError)
FAILURES = (httpx.HTTPError, WebSocketException, TimeoutError, KeyError, ValueError, LookupError, *DOWN)
