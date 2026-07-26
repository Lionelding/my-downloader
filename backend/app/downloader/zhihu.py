"""Zhihu-specific downloader.

Zhihu's HTML pages sit behind a JavaScript anti-bot challenge (``zse-ck``),
so yt-dlp and plain scraping get 403s. Two of their JSON APIs are open,
and they are all we need:

  * ``https://www.zhihu.com/api/v4/answers/{answer_id}?include=content``
        the answer body as HTML; each embedded video appears as
        ``<a class="video-box" ... data-lens-id="...">``
  * ``https://lens.zhihu.com/api/v4/videos/{lens_id}``
        per-quality streams (FHD/HD/SD) with freshly signed ``play_url``s
        — the signatures expire, which is why every download re-resolves
        instead of reusing URLs from an earlier probe.

Accepted link forms (the trailing number identifies the target):

  https://www.zhihu.com/question/<qid>/answer/<answer_id>   ← share button
  https://www.zhihu.com/answer/<answer_id>
  https://www.zhihu.com/video/<lens_id>                     ← player embed
  https://www.zhihu.com/zvideo/<zvideo_id>                  ← video post

If an answer embeds several videos, the first one is used.
"""

import html
import re
import subprocess
from pathlib import Path

import requests

from .base import (
    AUDIO_QUALITIES,
    ProgressCallback,
    SiteDownloader,
    require_ffmpeg,
)


class ZhihuDownloader(SiteDownloader):
    UA = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
    )

    _ANSWER_RE = re.compile(r"zhihu\.com/(?:question/\d+/)?answer/(\d+)")
    _LENS_RE = re.compile(r"zhihu\.com/video/(\d+)")
    _ZVIDEO_RE = re.compile(r"zhihu\.com/zvideo/(\d+)")
    _EMBED_RE = re.compile(r'data-lens-id="(\d+)"')
    _POSTER_RE = re.compile(r'data-poster="([^"]+)"')

    # ---- public interface -------------------------------------------------

    def probe(self, url: str) -> dict:
        media = self._resolve(url)
        return {
            "title": media["title"],
            "uploader": media["uploader"],
            "duration": media["duration"],
            "thumbnail": media["thumbnail"],
            "video_qualities": [v["label"] for v in media["variants"]],
            "audio_qualities": list(AUDIO_QUALITIES),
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
        variants = self._resolve(url)["variants"]
        if not variants:
            raise RuntimeError("No playable streams for this video")

        if mode == "video":
            pick = next(
                (v for v in variants if v["label"] == quality), variants[0]
            )
            target = dest_dir / f"{stem}.mp4"
            self._stream(pick["play_url"], target, on_progress)
            return target

        # Audio: the sound track is the same in every variant, so fetch the
        # smallest one and let ffmpeg extract the MP3 at the asked bitrate.
        require_ffmpeg()
        pick = variants[-1]
        source = dest_dir / f"{stem}.source.mp4"
        target = dest_dir / f"{stem}.mp3"
        try:
            self._stream(pick["play_url"], source, on_progress)
            on_progress(pick["size"] or 0, pick["size"], "processing")
            bitrate = quality.split()[0]  # "192 kbps" -> "192"
            proc = subprocess.run(
                [
                    "ffmpeg", "-y", "-loglevel", "error",
                    "-i", str(source),
                    "-vn", "-codec:a", "libmp3lame", "-b:a", f"{bitrate}k",
                    str(target),
                ],
                capture_output=True,
                text=True,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"ffmpeg failed: {proc.stderr.strip()[:200]}")
        finally:
            source.unlink(missing_ok=True)
        return target

    # ---- link resolution --------------------------------------------------

    def _resolve(self, url: str) -> dict:
        title = uploader = poster = None

        if m := self._ANSWER_RE.search(url):
            answer = self._get_json(
                f"https://www.zhihu.com/api/v4/answers/{m.group(1)}?include=content"
            )
            content = answer.get("content", "")
            embeds = self._EMBED_RE.findall(content)
            if not embeds:
                raise RuntimeError("No video found in that Zhihu answer")
            lens_id = embeds[0]
            title = (answer.get("question") or {}).get("title")
            uploader = (answer.get("author") or {}).get("name")
            if pm := self._POSTER_RE.search(content):
                poster = html.unescape(pm.group(1))
        elif m := self._LENS_RE.search(url):
            lens_id = m.group(1)
        elif m := self._ZVIDEO_RE.search(url):
            zvideo = self._get_json(
                f"https://www.zhihu.com/api/v4/zvideos/{m.group(1)}"
            )
            video = zvideo.get("video") or {}
            lens_id = str(video.get("video_id") or video.get("id") or "")
            if not lens_id:
                raise RuntimeError("Couldn't find the video behind this zvideo link")
            title = zvideo.get("title")
            uploader = (zvideo.get("author") or {}).get("name")
        else:
            raise RuntimeError(
                "Unrecognized Zhihu link — paste an answer, video, or zvideo URL"
            )

        lens = self._get_json(f"https://lens.zhihu.com/api/v4/videos/{lens_id}")
        variants = self._variants(lens)
        duration = next(
            (int(v["duration"]) for v in variants if v.get("duration")), None
        )
        return {
            "title": title or lens.get("title") or "Zhihu video",
            "uploader": uploader,
            "duration": duration,
            "thumbnail": poster or lens.get("cover_url"),
            "variants": variants,
        }

    @staticmethod
    def _variants(lens: dict) -> list[dict]:
        by_height: dict[int, dict] = {}
        for entry in (lens.get("playlist") or {}).values():
            height, play_url = entry.get("height"), entry.get("play_url")
            if not height or not play_url:
                continue
            best = by_height.get(height)
            if best is None or (entry.get("size") or 0) > (best.get("size") or 0):
                by_height[height] = entry
        return [
            {
                "label": f"{h}p",
                "size": e.get("size"),
                "duration": e.get("duration"),
                "play_url": e["play_url"],
            }
            for h, e in sorted(by_height.items(), reverse=True)
        ]

    # ---- http helpers -----------------------------------------------------

    def _headers(self) -> dict:
        # NB: adding a Referer makes Zhihu's open APIs return 403.
        return {"User-Agent": self.UA}

    def _get_json(self, url: str) -> dict:
        resp = requests.get(url, headers=self._headers(), timeout=20)
        resp.raise_for_status()
        return resp.json()

    def _stream(
        self, url: str, target: Path, on_progress: ProgressCallback
    ) -> None:
        try:
            with requests.get(
                url, headers=self._headers(), stream=True, timeout=30
            ) as resp:
                resp.raise_for_status()
                total = (
                    int(resp.headers["Content-Length"])
                    if "Content-Length" in resp.headers
                    else None
                )
                downloaded = 0
                on_progress(0, total, "downloading")
                with open(target, "wb") as fh:
                    for chunk in resp.iter_content(chunk_size=1 << 16):
                        fh.write(chunk)
                        downloaded += len(chunk)
                        on_progress(downloaded, total, "downloading")
        except BaseException:
            target.unlink(missing_ok=True)
            raise
