const BASE = '/api'

export const api = {
  // Chat
  async createSession(title: string = '新对话') {
    const res = await fetch(`${BASE}/chat/sessions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title }),
    })
    return res.json()
  },

  async listSessions() {
    const res = await fetch(`${BASE}/chat/sessions`)
    return res.json()
  },

  async getSession(id: string) {
    const res = await fetch(`${BASE}/chat/sessions/${id}`)
    return res.json()
  },

  // Knowledge
  async uploadDocument(file: File) {
    const form = new FormData()
    form.append('file', file)
    const res = await fetch(`${BASE}/knowledge/upload`, {
      method: 'POST',
      body: form,
    })
    if (!res.ok) throw new Error((await res.json()).detail)
    return res.json()
  },

  async listDocuments() {
    const res = await fetch(`${BASE}/knowledge/documents`)
    return res.json()
  },

  async deleteDocument(id: string) {
    await fetch(`${BASE}/knowledge/documents/${id}`, { method: 'DELETE' })
  },

  // Tasks
  async listTasks(status?: string) {
    const url = status ? `${BASE}/tasks?status=${status}` : `${BASE}/tasks`
    const res = await fetch(url)
    return res.json()
  },

  async updateTaskStatus(id: string, status: string) {
    const res = await fetch(`${BASE}/tasks/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status }),
    })
    return res.json()
  },

  async addTaskNote(id: string, note: string) {
    const res = await fetch(`${BASE}/tasks/${id}/note`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ note }),
    })
    return res.json()
  },
}

export function createChatSSE(sessionId: string, message: string, onEvent: (event: string, data: any) => void) {
  const url = `${BASE}/chat/send?session_id=${sessionId}`
  return fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
  }).then(async (response) => {
    const reader = response.body?.getReader()
    if (!reader) throw new Error('No response body')
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      let currentEvent = ''
      for (const line of lines) {
        if (line.startsWith('event: ')) {
          currentEvent = line.slice(7).trim()
        } else if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6))
            onEvent(currentEvent, data)
          } catch {
            onEvent(currentEvent, line.slice(6))
          }
        }
      }
    }
  })
}
