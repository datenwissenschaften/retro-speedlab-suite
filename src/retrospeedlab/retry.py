import re
from typing import TypeGuard

import httpx
from loguru import logger
from tenacity import RetryCallState, retry, retry_if_exception, stop_after_attempt, wait_exponential

ATTEMPTS = 4
LONGEST_RETRY_AFTER_SECONDS = 60.0
RETRY_AFTER = "Retry-After"
TOO_MANY_REQUESTS = 429
SERVER_ERROR = 500
backoff = wait_exponential(multiplier=2, max=30)
# How the lake's object store reports a server error or a timeout once its own retries ran out, as an OSError or a
# DeltaError; it retries only what may pass, so any retry marks the error transient. Matched by its message, since
# the lakehouse image that shares this module has no deltalake.
LAKE_SERVER_ERROR = re.compile(r"non-2xx status code: 5\d\d|after [1-9]\d* retries")


def rate_limited(error: BaseException) -> TypeGuard[httpx.HTTPStatusError]:
    return isinstance(error, httpx.HTTPStatusError) and error.response.status_code == TOO_MANY_REQUESTS


def asked_wait(error: BaseException) -> float:
    if not rate_limited(error) or RETRY_AFTER not in error.response.headers:
        return 0.0
    return float(error.response.headers[RETRY_AFTER])


def transient(error: BaseException) -> bool:
    if isinstance(error, httpx.TransportError):
        return True
    if isinstance(error, httpx.HTTPStatusError) and error.response.status_code >= SERVER_ERROR:
        return True
    if LAKE_SERVER_ERROR.search(str(error)):
        return True
    return rate_limited(error) and asked_wait(error) <= LONGEST_RETRY_AFTER_SECONDS


def failure(state: RetryCallState) -> BaseException:
    error = None if state.outcome is None else state.outcome.exception()
    if error is None:
        raise RuntimeError("tenacity retried a call that did not fail")
    return error


def waited(state: RetryCallState) -> float:
    return max(asked_wait(failure(state)), backoff(state))


def warn(state: RetryCallState) -> None:
    logger.warning(f"Retrying in {state.upcoming_sleep:.0f} s after {failure(state)!r}")


transient_retry = retry(
    retry=retry_if_exception(transient),
    stop=stop_after_attempt(ATTEMPTS),
    wait=waited,
    before_sleep=warn,
    reraise=True,
)
