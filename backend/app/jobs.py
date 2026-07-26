import re
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from . import downloader

DOWNLOADS_DIR = Path(__file__).resolve().parents[2] / "downloads"
MAX_PARALLEL_DOWNLOADS = 3
ACTIVE_STATUSES = ("queued", "downloading", "processing")


def _friendly_error(exc: Exception) -> str:
    message = re.sub(r"^ERROR:\s*", "", str(exc)).strip() or type(exc).__name__
    return message[:300]


@dataclass
class Job:
    id: str
    url: str
    site: str
    title: str
    mode: str
    quality: str
    created_at: str
    status: str = "queued"  # queued | downloading | processing | completed | failed
    progress: float = 0.0
    downloaded_bytes: int = 0
    total_bytes: int | None = None
    error: str | None = None
    path: Path | None = field(default=None, repr=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "url": self.url,
            "site": self.site,
            "title": self.title,
            "mode": self.mode,
            "quality": self.quality,
            "status": self.status,
            "progress": self.progress,
            "downloaded_bytes": self.downloaded_bytes,
            "total_bytes": self.total_bytes,
            "error": self.error,
            "created_at": self.created_at,
        }

    @property
    def download_name(self) -> str:
        safe = re.sub(r'[\\/:*?"<>|]', "_", self.title).strip()[:120] or "download"
        suffix = self.path.suffix if self.path else ""
        return f"{safe}{suffix}"


class JobStore:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._probes: dict[str, dict] = {}
        self._lock = threading.Lock()
        self._pool = ThreadPoolExecutor(max_workers=MAX_PARALLEL_DOWNLOADS)
        DOWNLOADS_DIR.mkdir(exist_ok=True)

    def remember_probe(self, result: dict) -> None:
        with self._lock:
            self._probes[result["url"]] = result

    def create(self, url: str, site: str, mode: str, quality: str) -> Job:
        with self._lock:
            probe = self._probes.get(url, {})
        job = Job(
            id=uuid.uuid4().hex[:12],
            url=url,
            site=site,
            title=probe.get("title", "download"),
            mode=mode,
            quality=quality,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        with self._lock:
            self._jobs[job.id] = job
        self._pool.submit(self._run, job)
        return job

    def list(self) -> list[Job]:
        with self._lock:
            return sorted(
                self._jobs.values(), key=lambda j: j.created_at, reverse=True
            )

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def delete(self, job_id: str) -> None:
        with self._lock:
            self._jobs.pop(job_id, None)

    def _run(self, job: Job) -> None:
        job.status = "downloading"

        def on_progress(downloaded: int, total: int | None, phase: str) -> None:
            if phase == "processing":
                job.status = "processing"
            elif job.status != "processing":
                job.downloaded_bytes = downloaded
                job.total_bytes = total
                if total:
                    job.progress = min(downloaded / total, 1.0)

        try:
            path = downloader.download(
                job.url, job.mode, job.quality, DOWNLOADS_DIR, job.id, on_progress
            )
        except Exception as exc:
            job.status = "failed"
            job.error = _friendly_error(exc)
        else:
            job.path = path
            job.progress = 1.0
            job.status = "completed"


store = JobStore()
