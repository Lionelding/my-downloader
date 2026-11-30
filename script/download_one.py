#!/Users/liqiang/miniconda3/envs/_music/bin/python
"""Download a single media link (audio by default) with yt-dlp.

Usage:
    script/download_one.py <url> [-o OUTPUT_DIR] [--video] [--keep-format]

Audio downloads are converted to MP3 (320 kbit/s) with ffmpeg unless
--keep-format is given.

Only single items are downloaded. If the link resolves to a playlist or album
(e.g. https://www.bilibili.com/audio/am...), the script stops and prints the
individual entry URLs so you can pick one.

Bilibili audio (https://www.bilibili.com/audio/au...) is special-cased: yt-dlp's
extractor only ever returns the 192 kbit/s stream, so we ask Bilibili's app API
for every quality tier and always take the best one (320 kbit/s when offered).
"""

import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import yt_dlp

BILI_AUDIO_RE = re.compile(r"https?://(?:www\.)?bilibili\.com/audio/au(?P<id>\d+)")
BILI_AUDIO_URL_API = "https://api.bilibili.com/audio/music-service-c/url"
USER_AGENT = "Mozilla/5.0"


def best_bilibili_audio(song_id: str) -> dict | None:
    """Return {'url', 'filesize', 'abr', 'desc'} for the highest quality tier, or None."""
    def call(quality: int) -> dict:
        query = urllib.parse.urlencode(
            {"songid": song_id, "quality": quality, "privilege": 2, "mid": 0, "platform": "android"}
        )
        req = urllib.request.Request(f"{BILI_AUDIO_URL_API}?{query}", headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=20) as resp:
            body = json.load(resp)
        if body.get("code") != 0:
            raise RuntimeError(f"Bilibili API error: {body.get('message') or body}")
        return body["data"]

    data = call(0)
    tiers = [q for q in (data.get("qualities") or []) if not q.get("require")]
    if not tiers:
        return None
    best = max(tiers, key=lambda q: q["type"])
    if best["type"] != data.get("type"):
        data = call(best["type"])
    cdns = data.get("cdns") or []
    if not cdns:
        return None
    return {
        "url": cdns[0],
        "filesize": data.get("size"),
        "abr": int(re.sub(r"\D", "", best.get("bps") or "0") or 0),
        "desc": f"{best.get('desc', '')} {best.get('bps', '')}".strip(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Download one link with yt-dlp.")
    parser.add_argument("url", help="Link to a single track or video")
    parser.add_argument(
        "-o", "--output-dir", default="downloads", help="Destination folder (default: ./downloads)"
    )
    parser.add_argument(
        "--video", action="store_true", help="Download best video+audio instead of audio only"
    )
    parser.add_argument(
        "--keep-format", action="store_true", help="Keep the original audio container instead of converting to MP3"
    )
    args = parser.parse_args()

    out_dir = Path(args.output_dir).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)

    opts = {
        "noplaylist": True,
        "outtmpl": str(out_dir / "%(title)s [%(id)s].%(ext)s"),
        "format": "bestvideo+bestaudio/best" if args.video else "bestaudio/best",
    }
    if not args.video and not args.keep_format:
        opts["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "320",
        }]

    # Flat probe: detect playlists without resolving every entry.
    with yt_dlp.YoutubeDL({**opts, "quiet": True, "extract_flat": "in_playlist"}) as ydl:
        info = ydl.extract_info(args.url, download=False)

    if info.get("_type") == "playlist":
        entries = info.get("entries") or []
        print(f"'{info.get('title')}' is a playlist/album with {len(entries)} entries.")
        print("This script downloads a single item. Pick one of these URLs:")
        for entry in entries:
            print(f"  {entry.get('webpage_url') or entry.get('url')}  {entry.get('title') or ''}")
        return 1

    bili = BILI_AUDIO_RE.match(args.url)
    if bili and not args.video:
        best = best_bilibili_audio(bili.group("id"))
        if best:
            print(f"Bilibili audio: using best quality ({best['desc']})")
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(args.url, download=False)
                info["formats"] = [{
                    "format_id": "best",
                    "url": best["url"],
                    "ext": "m4a",
                    "vcodec": "none",
                    "abr": best["abr"],
                    "filesize": best["filesize"],
                    # The 320k CDN rejects requests carrying a Referer or a Windows UA.
                    "http_headers": {"User-Agent": USER_AGENT},
                }]
                for key in ("requested_formats", "requested_downloads", "url", "format", "format_id", "http_headers"):
                    info.pop(key, None)
                ydl.process_video_result(info, download=True)
            print(f"Saved to {out_dir.resolve()}")
            return 0
        print("Bilibili quality list unavailable, falling back to yt-dlp default stream.")

    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([args.url])

    print(f"Saved to {out_dir.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
