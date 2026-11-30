"""Bilibili-specific downloader.

Reimplements scripts/download_bil.py from MusicAlbumUtils: plain yt-dlp,
plus ``cookiesfrombrowser`` so requests carry the logged-in Bilibili
session from Chrome. That session (VIP where applicable) is what unlocks
the high-resolution formats — combined with being in China via VPN for the
region-gated ones. No VPN handling happens here: when the VPN is up, the
same code simply sees more formats.

If cookie extraction fails (Chrome not installed, Keychain access denied),
we retry without cookies, so Bilibili keeps working at the resolutions
available to logged-out users.

Downloads go out as ranged requests (``http_chunk_size``): some of Bilibili's
CDN mirrors (seen on upos-sz-mirrorcosov.bilivideo.com) answer "HTTP Error
567" to a GET with no Range header, which is what yt-dlp sends by default.
Which mirror a stream lands on changes per request, so without this the
failure looks random.
"""

from pathlib import Path

from .base import ProgressCallback
from .ytdlp import YtDlpDownloader

COOKIES_BROWSER = "chrome"
HTTP_CHUNK_SIZE = 10 * 1024 * 1024

_BASE_OPTS = {"http_chunk_size": HTTP_CHUNK_SIZE}


class BilibiliDownloader(YtDlpDownloader):
    def __init__(self) -> None:
        super().__init__(
            extra_opts={**_BASE_OPTS, "cookiesfrombrowser": (COOKIES_BROWSER,)}
        )
        self._without_cookies = YtDlpDownloader(extra_opts=_BASE_OPTS)

    def probe(self, url: str) -> dict:
        try:
            result = super().probe(url)
            result["cookies_found"] = True
        except Exception as exc:
            if not self._cookie_problem(exc):
                raise
            result = self._without_cookies.probe(url)
            result["cookies_found"] = False
        return result

    def download(
        self,
        url: str,
        mode: str,
        quality: str,
        dest_dir: Path,
        stem: str,
        on_progress: ProgressCallback,
    ) -> Path:
        try:
            return super().download(url, mode, quality, dest_dir, stem, on_progress)
        except Exception as exc:
            if self._cookie_problem(exc):
                return self._without_cookies.download(
                    url, mode, quality, dest_dir, stem, on_progress
                )
            raise

    @staticmethod
    def _cookie_problem(exc: Exception) -> bool:
        message = str(exc).lower()
        return "cookie" in message or "keyring" in message or "keychain" in message
