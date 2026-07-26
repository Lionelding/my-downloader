"""Shared pieces for the per-site downloaders.

Every site downloader is a class exposing the same two methods; the package
``__init__`` routes calls to the right instance based on the URL's domain.
"""

import shutil
from pathlib import Path
from typing import Callable

# on_progress(downloaded_bytes, total_bytes_or_None, phase)
# where phase is "downloading" or "processing" (merging / converting)
ProgressCallback = Callable[[int, int | None, str], None]

# MP3 bitrates offered for every site — we transcode, so we pick these.
AUDIO_QUALITIES = ["320 kbps", "192 kbps", "128 kbps"]


class UnsupportedSiteError(Exception):
    pass


def require_ffmpeg() -> None:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError(
            "ffmpeg is required to produce MP3/MP4 files — install it "
            "with `brew install ffmpeg` and retry"
        )


class SiteDownloader:
    """Interface every site downloader implements.

    probe(url) -> dict
        Inspect a link without downloading. Returns title, uploader,
        duration (seconds), thumbnail (remote image URL), video_qualities,
        audio_qualities. The package dispatcher stamps ``site`` and ``url``
        onto the result. Raise to surface an error message in the UI.

    download(url, mode, quality, dest_dir, stem, on_progress) -> Path
        Fetch the media and write the finished file into dest_dir, named
        "<stem>.<ext>". mode is "video" (mp4) or "audio" (mp3); quality is
        one of the strings probe() returned for that mode. Report progress
        through on_progress (see ProgressCallback above). Return the
        finished file's Path; raise on failure.
    """

    def probe(self, url: str) -> dict:
        raise NotImplementedError

    def download(
        self,
        url: str,
        mode: str,
        quality: str,
        dest_dir: Path,
        stem: str,
        on_progress: ProgressCallback,
    ) -> Path:
        raise NotImplementedError
