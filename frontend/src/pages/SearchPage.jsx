import { useState } from 'react'
import { useNavigate } from 'react-router-dom'

export default function SearchPage() {
  const [url, setUrl] = useState('')
  const navigate = useNavigate()

  function onSubmit(e) {
    e.preventDefault()
    const trimmed = url.trim()
    if (!trimmed) return
    navigate(`/result?url=${encodeURIComponent(trimmed)}`)
  }

  return (
    <main className="search-page">
      <h1 className="wordmark">
        MY&#8209;DOWN<span className="wordmark-accent">LOADER</span>
      </h1>
      <p className="tagline">Save video or audio from YouTube, Bilibili, and Zhihu</p>
      <form className="search-form" onSubmit={onSubmit}>
        <input
          type="url"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="Paste a video link"
          aria-label="Video link"
          autoFocus
          required
        />
        <button type="submit" disabled={!url.trim()}>
          Search
        </button>
      </form>
      <p className="search-hint">No account needed. Files are prepared on your machine.</p>
    </main>
  )
}
