from collections.abc import Awaitable, Callable

from fastapi import Request, Response

HTML = "text/html"
CONTENT_TYPE = "content-type"
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "DENY",
}
CONTENT_SECURITY_POLICY = "default-src 'none'; frame-ancestors 'none'"


async def secure_headers(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    response = await call_next(request)
    response.headers.update(SECURITY_HEADERS)
    if CONTENT_TYPE not in response.headers or not response.headers[CONTENT_TYPE].startswith(HTML):
        response.headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
    return response
