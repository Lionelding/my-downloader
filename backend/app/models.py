from typing import Literal

from pydantic import BaseModel, HttpUrl

Mode = Literal["video", "audio"]


class ProbeRequest(BaseModel):
    url: HttpUrl


class ProbeResult(BaseModel):
    site: str
    url: str
    title: str
    uploader: str | None
    duration: int | None
    thumbnail: str | None
    video_qualities: list[str]
    audio_qualities: list[str]
    # True/False only for sites that use browser cookies (Bilibili);
    # null where the concept doesn't apply.
    cookies_found: bool | None = None
    # Set when the link is a playlist; the probe describes its first entry.
    playlist_count: int | None = None


class DownloadRequest(BaseModel):
    url: HttpUrl
    mode: Mode
    quality: str


class JobOut(BaseModel):
    id: str
    url: str
    site: str
    title: str
    mode: str
    quality: str
    status: str
    progress: float
    downloaded_bytes: int
    total_bytes: int | None
    error: str | None
    created_at: str
