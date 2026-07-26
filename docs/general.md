# Folder structure

```
my-downloader/
├── README.md                   # how to run both halves
├── start.sh                    # starts backend + frontend together; Ctrl-C stops both
├── .gitignore
├── docs/
│   └── general.md              # this file
├── downloads/                  # finished files land here (gitignored)
│
├── backend/                    # Python / FastAPI
│   ├── requirements.txt        # fastapi, uvicorn[standard], yt-dlp
│   └── app/
│       ├── __init__.py
│       ├── main.py             # FastAPI app, CORS, all routes
│       ├── models.py           # Pydantic schemas
│       ├── jobs.py             # in-memory job store + worker threads
│       └── downloader/         # ← per-site download logic
│           ├── __init__.py     # site detection + dispatch to the right class
│           ├── base.py         # SiteDownloader contract, shared constants
│           ├── ytdlp.py        # YtDlpDownloader (YouTube)
│           ├── bilibili.py     # BilibiliDownloader (yt-dlp + Chrome cookies, high-res/VIP)
│           └── zhihu.py        # ZhihuDownloader (answers/video/zvideo via JSON APIs)
│
└── frontend/                   # Vite + React
    ├── package.json
    ├── vite.config.js          # dev proxy: /api → http://127.0.0.1:8000
    ├── index.html
    └── src/
        ├── main.jsx
        ├── App.jsx             # routes: / (search) and /result (preview + download)
        ├── api.js              # fetch wrapper
        ├── styles.css
        ├── pages/
        │   ├── SearchPage.jsx  # page 1: Google-style search bar
        │   └── ResultPage.jsx  # page 2: preview, site icons, toggle, qualities, download
        └── components/
            ├── SiteIcons.jsx   # YouTube / Bilibili / Zhihu badges
            └── Waveform.jsx    # waveform-style progress bar
```
