from typing import Any

import httpx

from retrospeedlab.addresses import API_URL

ARTICLES = "/articles"
LINKEDIN = "/articles/linkedin"
VIEWS = "/articles/views"
CONNECT_URL = f"{API_URL}/articles/linkedin/connect"
TIMEOUT_SECONDS = 60.0
REFUSED = 422


class ArticleApi:
    def __init__(self, api: str, key: str) -> None:
        self.api = api
        self.headers = {"X-API-Key": key}

    def client(self) -> httpx.Client:
        return httpx.Client(base_url=self.api, headers=self.headers, timeout=TIMEOUT_SECONDS)

    def upload(self, slug: str, body: dict[str, Any]) -> None:
        with self.client() as backend:
            response = backend.put(f"{ARTICLES}/{slug}", json=body)
        if response.status_code == REFUSED:
            raise ValueError(f"The backend refused draft {slug}: {response.text}")
        response.raise_for_status()

    def state(self, slug: str) -> dict[str, Any]:
        with self.client() as backend:
            return backend.get(f"{ARTICLES}/{slug}").raise_for_status().json()

    def titles(self) -> list[str]:
        with self.client() as backend:
            listed = backend.get(ARTICLES).raise_for_status().json()
        return [article["title"] for article in listed]

    def views(self) -> dict[str, int]:
        with self.client() as backend:
            return backend.get(VIEWS).raise_for_status().json()

    def linkedin(self) -> dict[str, Any]:
        with self.client() as backend:
            return backend.get(LINKEDIN).raise_for_status().json()
