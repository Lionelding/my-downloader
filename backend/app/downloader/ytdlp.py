"""yt-dlp-backed downloader, used for YouTube and Bilibili."""

from pathlib import Path

from yt_dlp import YoutubeDL

from .base import (
    AUDIO_QUALITIES,
    ProgressCallback,
    SiteDownloader,
    require_ffmpeg,
)

# noplaylist only helps for "watch?v=…&list=…" links. A bare playlist URL has
# no single video to fall back to, so yt-dlp would resolve every entry —
# minutes of waiting on a long list. playlist_items caps that at the first one,
# which is all this app downloads.
_QUIET_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "noplaylist": True,
    "playlist_items": "1",
}


class YtDlpDownloader(SiteDownloader):
    def __init__(self, extra_opts: dict | None = None) -> None:
        # Merged into every yt-dlp call — lets subclasses add things like
        # cookiesfrombrowser without overriding probe/download.
        self._extra_opts = extra_opts or {}

    def probe(self, url: str) -> dict:
        with YoutubeDL({**_QUIET_OPTS, **self._extra_opts}) as ydl:
            info = ydl.extract_info(url, download=False)
        playlist_count = None
        if info.get("_type") == "playlist":
            entries = list(info.get("entries") or [])
            if not entries:
                raise RuntimeError("That playlist has no playable videos")
            playlist_count = info.get("playlist_count") or len(entries)
            info = entries[0]

        heights = sorted(
            {
                f["height"]
                for f in info.get("formats", [])
                if f.get("vcodec") not in (None, "none") and f.get("height")
            },
            reverse=True,
        )

        return {
            "title": info.get("title") or "Untitled",
            "uploader": info.get("uploader") or info.get("channel"),
            "duration": int(info["duration"]) if info.get("duration") else None,
            "thumbnail": info.get("thumbnail"),
            "video_qualities": [f"{h}p" for h in heights][:8],
            "audio_qualities": list(AUDIO_QUALITIES),
            "playlist_count": playlist_count,
        }

    def download(
        self,
        url: str,
        mode: str,
        quality: str,
        dest_dir: Path,
        stem: str,
        on_progress: ProgressCallback,
    ) -> Path:
        require_ffmpeg()

        def hook(d: dict) -> None:
            if d["status"] == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate")
                on_progress(d.get("downloaded_bytes", 0), total, "downloading")
            elif d["status"] == "finished":
                done = d.get("total_bytes") or d.get("downloaded_bytes", 0)
                on_progress(done, d.get("total_bytes"), "processing")

        opts = {
            **_QUIET_OPTS,
            **self._extra_opts,
            "outtmpl": str(dest_dir / f"{stem}.%(ext)s"),
            "progress_hooks": [hook],
        }
        if mode == "audio":
            bitrate = quality.split()[0]  # "192 kbps" -> "192"
            opts["format"] = "bestaudio/best"
            opts["postprocessors"] = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": bitrate,
                }
            ]
        else:
            height = quality.rstrip("p")  # "1080p" -> "1080"
            opts["format"] = (
                f"bestvideo[height<=?{height}]+bestaudio/best[height<=?{height}]"
            )
            opts["merge_output_format"] = "mp4"

        with YoutubeDL(opts) as ydl:
            ydl.download([url])

        wanted_suffix = ".mp3" if mode == "audio" else ".mp4"
        results = [
            p
            for p in dest_dir.glob(f"{stem}.*")
            if p.suffix not in (".part", ".ytdl")
        ]
        if not results:
            raise RuntimeError("Download finished but no output file was produced")
        results.sort(key=lambda p: p.suffix != wanted_suffix)
        return results[0]
