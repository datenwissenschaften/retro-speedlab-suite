import asyncio

from starlette.types import Message

from tests.backend.test_attempts import UPLOAD, app


def test_an_upload_whose_client_leaves_mid_body_ends_as_a_refused_request() -> None:
    messages: list[Message] = [
        {"type": "http.request", "body": b"\xff\xd8", "more_body": True},
        {"type": "http.disconnect"},
    ]
    sent: list[Message] = []

    async def receive() -> Message:
        return messages.pop(0)

    async def send(message: Message) -> None:
        sent.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "PUT",
        "scheme": "http",
        "path": "/live/attempts.jpg",
        "raw_path": b"/live/attempts.jpg",
        "query_string": b"",
        "headers": [(name.lower().encode(), value.encode()) for name, value in UPLOAD.items()],
        "client": ("testclient", 50000),
        "server": ("testserver", 80),
    }

    asyncio.run(app(scope, receive, send))

    assert sent[0]["status"] == 400
