import base64
import json

import respx

from retrospeedlab.backend.promotion.networks.bluesky import TIMEOUT_SECONDS, publish

XRPC = "https://bsky.social/xrpc"
DID = "did:plc:retrospeedlab"
HANDLE = "retrospeedlab.bsky.social"
SETTINGS = {"handle": HANDLE, "app_password": "secret"}
BLOB = {"$type": "blob", "ref": {"$link": "bafkreihash"}, "mimeType": "image/png", "size": 3}


def encoded(part: dict[str, object]) -> str:
    return base64.urlsafe_b64encode(json.dumps(part).encode()).decode().rstrip("=")


JWT = f"{encoded({'alg': 'none'})}.{encoded({'exp': 4102444800, 'sub': DID})}.c2lnbmF0dXJl"


@respx.mock(base_url=XRPC)
def test_a_picture_post_uploads_with_more_time_than_the_httpx_default(respx_mock: respx.MockRouter) -> None:
    session = {"accessJwt": JWT, "refreshJwt": JWT, "handle": HANDLE, "did": DID}
    respx_mock.post("/com.atproto.server.createSession").respond(json=session)
    respx_mock.get("/app.bsky.actor.getProfile").respond(json={"did": DID, "handle": HANDLE})
    upload = respx_mock.post("/com.atproto.repo.uploadBlob").respond(json={"blob": BLOB})
    created = {"uri": f"at://{DID}/app.bsky.feed.post/3kpost", "cid": "bafyreicid"}
    respx_mock.post("/com.atproto.repo.createRecord").respond(json=created)

    posted = publish(SETTINGS, "A new record", ("speedrun",), "https://www.retrospeedlab.com", b"png")

    assert posted.url == f"https://bsky.app/profile/{HANDLE}/post/3kpost"
    assert upload.calls[0].request.extensions["timeout"]["write"] == TIMEOUT_SECONDS
