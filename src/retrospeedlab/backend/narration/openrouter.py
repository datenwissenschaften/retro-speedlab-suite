import httpx

from retrospeedlab.retry import transient_retry

COMPLETIONS_URL = "https://openrouter.ai/api/v1/chat/completions"
REQUEST_TIMEOUT_SECONDS = 30.0
REASONING_TOKENS = 4096
ANSWER_TOKENS = 1000


@transient_retry
async def complete(openrouter: dict[str, str], system: str, prompt: str) -> str:
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        response = await client.post(
            COMPLETIONS_URL,
            headers={"Authorization": f"Bearer {openrouter['api_key']}"},
            json={
                "model": openrouter["model"],
                "max_tokens": REASONING_TOKENS + ANSWER_TOKENS,
                "reasoning": {"max_tokens": REASONING_TOKENS},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            },
        )
        response.raise_for_status()
    choice = response.json()["choices"][0]
    content = choice["message"]["content"]
    if not isinstance(content, str):
        reason, refusal = choice["finish_reason"], choice["message"]["refusal"]
        raise ValueError(f"OpenRouter answered without text: finish {reason!r}, refusal {refusal!r}")
    return content
