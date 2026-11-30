import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { fileUrl, getJob, probeUrl, startDownload } from '../api.js'
import { SiteBadges } from '../components/SiteIcons.jsx'
import Waveform from '../components/Waveform.jsx'

const ACTIVE = ['queued', 'downloading', 'processing']

function formatBytes(n) {
  if (n == null) return null
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(0)} KB`
  if (n < 1024 * 1024 * 1024) return `${(n / 1024 / 1024).toFixed(1)} MB`
  return `${(n / 1024 / 1024 / 1024).toFixed(2)} GB`
}

function formatDuration(s) {
  if (s == null) return null
  const m = Math.floor(s / 60)
  const sec = `${s % 60}`.padStart(2, '0')
  return m >= 60
    ? `${Math.floor(m / 60)}:${`${m % 60}`.padStart(2, '0')}:${sec}`
    : `${m}:${sec}`
}

function saveFile(id) {
  const a = document.createElement('a')
  a.href = fileUrl(id)
  a.download = ''
  document.body.appendChild(a)
  a.click()
  a.remove()
}

function progressText(job) {
  if (job.status === 'queued') return 'Waiting to start…'
  if (job.status === 'processing')
    return job.mode === 'audio' ? 'Converting to MP3…' : 'Merging streams…'
  if (job.status === 'downloading') {
    const done = formatBytes(job.downloaded_bytes)
    const total = formatBytes(job.total_bytes)
    if (!total) return `Downloading — ${done}`
    return `Downloading — ${Math.round(job.progress * 100)}% · ${done} / ${total}`
  }
  if (job.status === 'completed') return 'Done — saved to your browser downloads'
  return job.error || 'Something went wrong'
}

export default function ResultPage() {
  const [params] = useSearchParams()
  const url = params.get('url') ?? ''

  const [media, setMedia] = useState(null)
  const [probeError, setProbeError] = useState(null)
  const [mode, setMode] = useState('audio')
  const [quality, setQuality] = useState(null)
  const [job, setJob] = useState(null)
  const [jobError, setJobError] = useState(null)
  const [toast, setToast] = useState(null)
  const savedOnce = useRef(false)

  useEffect(() => {
    setMedia(null)
    setProbeError(null)
    if (!url) return
    let stale = false
    probeUrl(url)
      .then((data) => !stale && setMedia(data))
      .catch((err) => !stale && setProbeError(err.message))
    return () => {
      stale = true
    }
  }, [url])

  useEffect(() => {
    if (media?.cookies_found == null) return
    setToast(
      media.cookies_found
        ? {
            kind: 'ok',
            text: 'Chrome cookies found — downloading with your Bilibili session',
          }
        : {
            kind: 'warn',
            text: 'Chrome cookies unavailable — anonymous quality caps apply',
          },
    )
    const t = setTimeout(() => setToast(null), 6000)
    return () => clearTimeout(t)
  }, [media])

  const jobActive = job != null && ACTIVE.includes(job.status)

  useEffect(() => {
    if (!jobActive) return
    const t = setTimeout(() => {
      getJob(job.id)
        .then(setJob)
        .catch(() => {})
    }, 700)
    return () => clearTimeout(t)
  }, [job, jobActive])

  useEffect(() => {
    if (job?.status === 'completed' && !savedOnce.current) {
      savedOnce.current = true
      saveFile(job.id)
    }
  }, [job])

  function switchMode(next) {
    if (jobActive) return
    setMode(next)
    setQuality(null)
  }

  async function onDownload() {
    setJobError(null)
    savedOnce.current = false
    setJob(null)
    try {
      setJob(await startDownload(url, mode, quality))
    } catch (err) {
      setJobError(err.message)
    }
  }

  const qualities =
    media == null
      ? []
      : mode === 'video'
        ? media.video_qualities
        : media.audio_qualities

  return (
    <main className="result-page">
      {toast && (
        <div className={`toast toast--${toast.kind}`} role="status">
          <span className="toast-dot" aria-hidden="true" />
          {toast.text}
          <button
            className="toast-close"
            onClick={() => setToast(null)}
            aria-label="Dismiss"
          >
            ×
          </button>
        </div>
      )}
      <nav className="topbar">
        <Link to="/" className="back-link">
          ← New search
        </Link>
      </nav>

      {!url && (
        <p className="notice">
          No link given. <Link to="/">Go back and paste one.</Link>
        </p>
      )}

      {url && !media && !probeError && (
        <div className="probe-wait">
          <Waveform seed={url} state="indeterminate" />
          <p className="mono-line">Reading link…</p>
        </div>
      )}

      {probeError && (
        <div className="probe-wait">
          <p className="notice notice--error">{probeError}</p>
          <p className="mono-line">
            <Link to="/">Try another link</Link>
          </p>
        </div>
      )}

      {media && (
        <div className="result-grid">
          <section className="media-pane">
            {media.thumbnail ? (
              <img
                className="thumb"
                src={media.thumbnail}
                alt=""
                referrerPolicy="no-referrer"
              />
            ) : (
              <div className="thumb thumb--empty">♪</div>
            )}
            <h1 className="media-title">{media.title}</h1>
            <p className="media-meta">
              {[media.uploader, formatDuration(media.duration)]
                .filter(Boolean)
                .join(' · ')}
            </p>
            {media.playlist_count > 1 && (
              <p className="notice">
                Playlist of {media.playlist_count} — this downloads the first
                item only.
              </p>
            )}
            <SiteBadges active={media.site} />
          </section>

          <section className="dl-pane">
            <div className="seg" role="tablist" aria-label="Download type">
              {['video', 'audio'].map((m) => (
                <button
                  key={m}
                  role="tab"
                  aria-selected={mode === m}
                  className={mode === m ? 'seg-btn is-on' : 'seg-btn'}
                  onClick={() => switchMode(m)}
                  disabled={jobActive}
                >
                  {m === 'video' ? 'Video · MP4' : 'Audio · MP3'}
                </button>
              ))}
            </div>

            {qualities.length === 0 ? (
              <p className="notice">No {mode} streams found for this link.</p>
            ) : (
              <ul className="quality-list">
                {qualities.map((q) => (
                  <li key={q}>
                    <label className={quality === q ? 'quality is-on' : 'quality'}>
                      <input
                        type="radio"
                        name="quality"
                        value={q}
                        checked={quality === q}
                        onChange={() => setQuality(q)}
                        disabled={jobActive}
                      />
                      <span>{q}</span>
                    </label>
                  </li>
                ))}
              </ul>
            )}

            {quality && (
              <button
                className="dl-btn"
                onClick={onDownload}
                disabled={jobActive}
              >
                {jobActive ? 'Preparing…' : 'Download'}
              </button>
            )}

            {jobError && <p className="notice notice--error">{jobError}</p>}

            {job && (
              <div className="job">
                <Waveform
                  seed={job.id}
                  state={
                    job.status === 'completed'
                      ? 'done'
                      : job.status === 'failed'
                        ? 'failed'
                        : job.status === 'downloading' && job.total_bytes
                          ? 'active'
                          : 'indeterminate'
                  }
                  progress={job.progress}
                />
                <p
                  className={
                    job.status === 'failed'
                      ? 'mono-line mono-line--error'
                      : 'mono-line'
                  }
                >
                  {progressText(job)}
                </p>
                {job.status === 'completed' && (
                  <button className="save-again" onClick={() => saveFile(job.id)}>
                    Save again
                  </button>
                )}
              </div>
            )}
          </section>
        </div>
      )}
    </main>
  )
}
