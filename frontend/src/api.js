async function request(path, options) {
  let resp
  try {
    resp = await fetch(path, options)
  } catch {
    throw new Error("Can't reach the backend — is it running on port 8000?")
  }
  if (!resp.ok) {
    let detail = `${resp.status} ${resp.statusText}`
    try {
      const body = await resp.json()
      if (body.detail) {
        detail = Array.isArray(body.detail)
          ? "That doesn't look like a valid link"
          : body.detail
      }
    } catch {
      /* keep the status text */
    }
    throw new Error(detail)
  }
  return resp.status === 204 ? null : resp.json()
}

const json = (payload) => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(payload),
})

export const probeUrl = (url) => request('/api/probe', json({ url }))
export const startDownload = (url, mode, quality) =>
  request('/api/downloads', json({ url, mode, quality }))
export const getJob = (id) => request(`/api/downloads/${id}`)
export const fileUrl = (id) => `/api/downloads/${id}/file`
