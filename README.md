# my-downloader

Paste a YouTube, Bilibili, or Zhihu link, preview it, and save the video (MP4)
or just the audio (MP3). Two pages, no login.

## Prerequisites

- Python 3.11+
- Node.js 18+
- **ffmpeg** on your PATH (`brew install ffmpeg`) — required for MP3
  conversion and video/audio merging

## Run it

One command starts both halves (backend :8000, frontend :5173); Ctrl-C stops
both. It uses the `_music` conda env by default (override with `PYTHON_BIN`)
and runs `npm install` on first use:

```sh
./start.sh
```

<details>
<summary>Or run the two halves manually</summary>

Terminal 1 — backend (port 8000):

```sh
cd backend
conda activate _music
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Terminal 2 — frontend (port 5173):

```sh
cd frontend
npm install
npm run dev
```

</details>

Open http://localhost:5173. Finished files are also kept in `downloads/` at
the project root.

## Plugging in your own download script

The API only ever touches two functions, both in
`backend/app/downloader.py`:

- `probe(url)` — metadata + available qualities for the preview page
- `download(url, mode, quality, dest_dir, stem, on_progress)` — produce the
  file, reporting progress through the callback

Replace their bodies (or delegate to your own module) and nothing else needs
to change. The contract is documented in that file's docstring. The default
implementation uses yt-dlp.

## API

| Method | Path                        | Purpose                                  |
| ------ | --------------------------- | ---------------------------------------- |
| POST   | `/api/probe`                | Inspect a link (title, thumbnail, qualities) |
| POST   | `/api/downloads`            | Start a download job                     |
| GET    | `/api/downloads/{id}`       | Job status + progress                    |
| GET    | `/api/downloads/{id}/file`  | Fetch the finished file                  |
| DELETE | `/api/downloads/{id}`       | Remove a finished/failed job             |
| GET    | `/api/health`               | Liveness check                           |
