// API helpers - token-authenticated calls to the FastAPI backend.
const TOKEN_KEY = 'alumnx_token'

export const getToken = () => localStorage.getItem(TOKEN_KEY)
export const setToken = (t) => localStorage.setItem(TOKEN_KEY, t)
export const clearToken = () => localStorage.removeItem(TOKEN_KEY)

function headers() {
  const h = { 'Content-Type': 'application/json' }
  const t = getToken()
  if (t) h['X-User-Token'] = t
  return h
}

async function handle(r) {
  if (r.status === 401) { clearToken(); window.location.reload(); }
  if (!r.ok) {
    let detail = r.statusText
    try {
      const j = await r.json()
      if (typeof j.detail === 'string') detail = j.detail
      else if (j.detail) detail = JSON.stringify(j.detail)
    } catch { /* non-JSON body */ }
    throw new Error(detail)
  }
  return r.json()
}

export async function login(name) {
  const u = await handle(await fetch('/api/auth/login', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name }),
  }))
  setToken(u.token)
  return u
}

export async function me() {
  return handle(await fetch('/api/me', { headers: headers() }))
}

export async function listConversations() {
  return handle(await fetch('/api/conversations', { headers: headers() }))
}

export async function newConversation() {
  return handle(await fetch('/api/conversations', {
    method: 'POST', headers: headers(), body: JSON.stringify({}),
  }))
}

export async function getMessages(convId) {
  return handle(await fetch(`/api/conversations/${convId}/messages`, { headers: headers() }))
}

/** POST /chat and consume the SSE stream. onEvent receives each parsed event. */
export async function streamChat(convId, text, onEvent) {
  const r = await fetch('/api/chat', {
    method: 'POST', headers: headers(),
    body: JSON.stringify({ conversation_id: convId, text }),
  })
  if (!r.ok) {
    let detail = r.statusText
    try { detail = (await r.json()).detail || detail } catch { /* ignore */ }
    throw new Error(detail)
  }
  const reader = r.body.getReader()
  const decoder = new TextDecoder()
  let buf = ''
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    buf += decoder.decode(value, { stream: true })
    const parts = buf.split('\n\n')
    buf = parts.pop()
    for (const part of parts) {
      const line = part.split('\n').find((l) => l.startsWith('data: '))
      if (line) {
        try { onEvent(JSON.parse(line.slice(6))) } catch { /* skip malformed */ }
      }
    }
  }
}

export async function uploadResume(convId, file) {
  const fd = new FormData()
  fd.append('conversation_id', convId)
  fd.append('file', file)
  const r = await fetch('/api/upload/resume', {
    method: 'POST', headers: { 'X-User-Token': getToken() }, body: fd,
  })
  return handle(r)
}

export async function sendFeedback(messageId, rating) {
  return handle(await fetch('/api/feedback', {
    method: 'POST', headers: headers(),
    body: JSON.stringify({ message_id: messageId, rating }),
  }))
}

export async function getAnalytics() {
  return handle(await fetch('/api/analytics', { headers: headers() }))
}

export async function getBudget() {
  return handle(await fetch('/api/budget', { headers: headers() }))
}
