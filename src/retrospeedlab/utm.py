from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def utm_link(url: str, source: str, campaign: str, content: str) -> str:
    tags = {"utm_source": source, "utm_campaign": campaign, "utm_content": content}
    missing = [name for name, value in tags.items() if not value]
    if missing:
        raise ValueError(f"The link to {url} misses {', '.join(missing)}")
    parts = urlsplit(url)
    return urlunsplit(parts._replace(query=urlencode([*parse_qsl(parts.query), *tags.items()])))
