from tenacity import retry, retry_if_exception_type, stop_after_attempt

REFUSAL_ATTEMPTS = 2

refusal_retry = retry(
    retry=retry_if_exception_type(ValueError),
    stop=stop_after_attempt(REFUSAL_ATTEMPTS),
    reraise=True,
)
