from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

import httpx

from retrospeedlab.retry import transient_retry

from .posted import Performance, Posted

TOKEN_URL = "https://oauth2.googleapis.com/token"
REPORTS_URL = "https://youtubeanalytics.googleapis.com/v2/reports"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
UPLOAD_PARAMS = {"uploadType": "resumable", "part": "snippet,status"}
SHORT_URL = "https://www.youtube.com/shorts/{video}"
METRICS = "views,averageViewDuration,likes,subscribersGained"
FIRST_DAY = "2026-01-01"
TIMEOUT_SECONDS = 30.0
UPLOAD_TIMEOUT_SECONDS = 600.0
MP4 = "video/mp4"
GAMING = "20"
LANGUAGE = "en"
SHORTS = "#Shorts"
TAGS = ("speedrun", "gamedev", "retrogaming", "AI", "pixelart", "Shorts")
HASHTAGS = f"{SHORTS} #speedrun #gamedev #retrogaming"
PUBLISH_AT = "%Y-%m-%dT%H:%M:%SZ"
QUOTA_REASONS = ("quotaExceeded", "uploadLimitExceeded")


class QuotaExceeded(Exception):
    pass


@dataclass(slots=True, frozen=True)
class Video:
    title: str
    description: str
    publish_at: datetime | None


def access_token(settings: dict[str, str]) -> str:
    credentials = {
        "client_id": settings["client_id"],
        "client_secret": settings["client_secret"],
        "refresh_token": settings["refresh_token"],
        "grant_type": "refresh_token",
    }
    response = httpx.post(TOKEN_URL, data=credentials, timeout=TIMEOUT_SECONDS)
    return response.raise_for_status().json()["access_token"]


def performance(settings: dict[str, str], post_id: str) -> Performance:
    params = {
        "ids": "channel==MINE",
        "startDate": FIRST_DAY,
        "endDate": date.today().isoformat(),
        "metrics": METRICS,
        "filters": f"video=={post_id}",
    }
    headers = {"Authorization": f"Bearer {access_token(settings)}"}
    report = httpx.get(REPORTS_URL, params=params, headers=headers, timeout=TIMEOUT_SECONDS).raise_for_status().json()
    if "rows" not in report or not report["rows"]:
        return Performance(views=0, likes=0, reposts=None, replies=None, average_view_seconds=0.0, subscribers_gained=0)
    views, average, likes, subscribers = report["rows"][0]
    return Performance(
        views=int(views),
        likes=int(likes),
        reposts=None,
        replies=None,
        average_view_seconds=float(average),
        subscribers_gained=int(subscribers),
    )


def visibility(publish_at: datetime | None) -> dict[str, object]:
    if publish_at is None:
        return {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    scheduled = publish_at.astimezone(UTC).strftime(PUBLISH_AT)
    return {"privacyStatus": "private", "publishAt": scheduled, "selfDeclaredMadeForKids": False}


def metadata(video: Video) -> dict[str, object]:
    snippet = {
        "title": video.title,
        "description": video.description,
        "tags": list(TAGS),
        "categoryId": GAMING,
        "defaultLanguage": LANGUAGE,
    }
    return {"snippet": snippet, "status": visibility(video.publish_at)}


def checked(response: httpx.Response) -> httpx.Response:
    if response.status_code == httpx.codes.FORBIDDEN:
        reasons = [error["reason"] for error in response.json()["error"]["errors"]]
        if any(reason in QUOTA_REASONS for reason in reasons):
            raise QuotaExceeded(f"YouTube refused the upload: {', '.join(reasons)}")
    return response.raise_for_status()


@transient_retry
def upload_session(token: str, file: Path, video: Video) -> str:
    headers = {
        "Authorization": f"Bearer {token}",
        "X-Upload-Content-Type": MP4,
        "X-Upload-Content-Length": str(file.stat().st_size),
    }
    response = httpx.post(
        UPLOAD_URL, params=UPLOAD_PARAMS, headers=headers, json=metadata(video), timeout=TIMEOUT_SECONDS
    )
    return checked(response).headers["Location"]


@transient_retry
def sent_video(session: str, token: str, file: Path) -> str:
    headers = {"Authorization": f"Bearer {token}", "Content-Type": MP4}
    response = httpx.put(session, headers=headers, content=file.read_bytes(), timeout=UPLOAD_TIMEOUT_SECONDS)
    return checked(response).json()["id"]


def upload(settings: dict[str, str], file: Path, video: Video) -> Posted:
    token = access_token(settings)
    uploaded = sent_video(upload_session(token, file, video), token, file)
    return Posted(uploaded, SHORT_URL.format(video=uploaded))
