"""Integration point for the core download logic.

The API server calls ``probe()`` and ``download()`` from this package.
Each supported site maps to a downloader class exposing those same two
methods (the contract lives in ``base.SiteDownloader``):

    ytdlp.YtDlpDownloader       — YouTube (yt-dlp)
    bilibili.BilibiliDownloader — Bilibili (yt-dlp + Chrome cookies for
                                  high-res / VIP formats; VPN handles region)
    zhihu.ZhihuDownloader       — Zhihu answers / video pages (open JSON APIs)

To plug your own script in for a site, write a class with the same two
methods and point ``_DOWNLOADERS`` at an instance of it — nothing outside
this package needs to change.
"""

from pathlib import Path
from urllib.parse import urlparse

from .base import (  # noqa: F401  (re-exported for the API layer)
    AUDIO_QUALITIES,
    ProgressCallback,
    SiteDownloader,
    UnsupportedSiteError,
)
from .bilibili import BilibiliDownloader
from .ytdlp import YtDlpDownloader
from .zhihu import ZhihuDownloader

SITE_DOMAINS = {
    "youtube": ("youtube.com", "youtu.be"),
    "bilibili": ("bilibili.com", "b23.tv"),
    "zhihu": ("zhihu.com",),
}

_DOWNLOADERS: dict[str, SiteDownloader] = {
    "youtube": YtDlpDownloader(),
    "bilibili": BilibiliDownloader(),
    "zhihu": ZhihuDownloader(),
}


def detect_site(url: str) -> str | None:
    host = (urlparse(url).hostname or "").lower()
    for site, domains in SITE_DOMAINS.items():
        if any(host == d or host.endswith("." + d) for d in domains):
            return site
    return None


def _downloader_for(url: str) -> tuple[str, SiteDownloader]:
    site = detect_site(url)
    if site is None:
        raise UnsupportedSiteError(
            "Only YouTube, Bilibili, and Zhihu links are supported"
        )
    return site, _DOWNLOADERS[site]


def probe(url: str) -> dict:
    site, dl = _downloader_for(url)
    result = dl.probe(url)
    result["site"] = site
    result["url"] = url
    return result


def download(
    url: str,
    mode: str,
    quality: str,
    dest_dir: Path,
    stem: str,
    on_progress: ProgressCallback,
) -> Path:
    _, dl = _downloader_for(url)
    return dl.download(url, mode, quality, dest_dir, stem, on_progress)
