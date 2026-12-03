from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient

from retrospeedlab.backend.live.attempts import FRESH_FOR
from retrospeedlab.backend.live.router import attempts, router

JPEG = b"\xff\xd8\xff\xe0mosaic"
UPLOAD = {"X-API-Key": "upload-key", "X-Seeds": "11,7,3"}

app = FastAPI()
app.include_router(router)
client = TestClient(app)


def test_the_attempts_mosaic_is_served_with_its_seeds_while_fresh() -> None:
    assert client.get("/live/attempts.jpg").status_code == 404
    assert client.put("/live/attempts.jpg", content=JPEG, headers={"X-Seeds": "1"}).status_code == 422
    assert client.put("/live/attempts.jpg", content=b"png", headers=UPLOAD).status_code == 422
    assert client.put("/live/attempts.jpg", content=JPEG, headers={**UPLOAD, "X-Seeds": "a"}).status_code == 422
    assert client.put("/live/attempts.jpg", content=JPEG, headers=UPLOAD).status_code == 204
    response = client.get("/live/attempts.jpg")
    assert response.content == JPEG
    assert response.headers["Cache-Control"] == "no-cache"
    assert response.headers["X-Seeds"] == "11,7,3"
    assert response.headers["Last-Modified"].endswith("GMT")
    attempts.received_at = datetime.now(UTC) - FRESH_FOR
    assert client.get("/live/attempts.jpg").status_code == 404


def test_commentary_reports_lines() -> None:
    body = client.get("/live/commentary").json()
    assert body == {"lines": []}
