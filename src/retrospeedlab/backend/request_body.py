from fastapi import HTTPException, Request, status
from starlette.requests import ClientDisconnect

CONTENT_LENGTH = "content-length"


def too_large(max_bytes: int) -> HTTPException:
    return HTTPException(status_code=status.HTTP_413_CONTENT_TOO_LARGE, detail=f"The body exceeds {max_bytes} bytes")


async def capped_body(request: Request, max_bytes: int) -> bytes:
    if CONTENT_LENGTH in request.headers and int(request.headers[CONTENT_LENGTH]) > max_bytes:
        raise too_large(max_bytes)
    body = bytearray()
    try:
        async for chunk in request.stream():
            body += chunk
            if len(body) > max_bytes:
                raise too_large(max_bytes)
    except ClientDisconnect as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="The client left before the body ended"
        ) from error
    return bytes(body)
