from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from . import downloader
from .jobs import ACTIVE_STATUSES, store
from .models import DownloadRequest, JobOut, ProbeRequest, ProbeResult

app = FastAPI(title="my-downloader")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/probe", response_model=ProbeResult)
def probe(req: ProbeRequest):
    url = str(req.url)
    try:
        result = downloader.probe(url)
    except downloader.UnsupportedSiteError as exc:
        raise HTTPException(422, str(exc))
    except Exception as exc:
        raise HTTPException(502, f"Could not read that link: {str(exc)[:300]}")
    store.remember_probe(result)
    return result


@app.post("/api/downloads", response_model=JobOut, status_code=201)
def create_download(req: DownloadRequest):
    url = str(req.url)
    site = downloader.detect_site(url)
    if site is None:
        raise HTTPException(422, "Only YouTube, Bilibili, and Zhihu links are supported")
    job = store.create(url, site, req.mode, req.quality)
    return job.to_dict()


@app.get("/api/downloads", response_model=list[JobOut])
def list_downloads():
    return [job.to_dict() for job in store.list()]


@app.get("/api/downloads/{job_id}", response_model=JobOut)
def get_download(job_id: str):
    job = store.get(job_id)
    if job is None:
        raise HTTPException(404, "No such download")
    return job.to_dict()


@app.get("/api/downloads/{job_id}/file")
def get_file(job_id: str):
    job = store.get(job_id)
    if job is None:
        raise HTTPException(404, "No such download")
    if job.status != "completed" or job.path is None:
        raise HTTPException(409, "Download is not finished yet")
    if not job.path.is_file():
        raise HTTPException(410, "File no longer exists on disk")
    media_type = "audio/mpeg" if job.mode == "audio" else "video/mp4"
    return FileResponse(job.path, media_type=media_type, filename=job.download_name)


@app.delete("/api/downloads/{job_id}", status_code=204)
def delete_download(job_id: str):
    job = store.get(job_id)
    if job is None:
        raise HTTPException(404, "No such download")
    if job.status in ACTIVE_STATUSES:
        raise HTTPException(409, "Download is still in progress")
    store.delete(job_id)
