import type { Envelope } from "./types"

const SID = "lizx_sid"
const TOKEN = "lizx_token"

export class ApiError extends Error {
  status: number

  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

export function sessionId() {
  let value = localStorage.getItem(SID)
  if (!value) {
    value = crypto.randomUUID()
    localStorage.setItem(SID, value)
  }
  return value
}

export function authToken() {
  return localStorage.getItem(TOKEN)
}

export function setToken(value: string | null) {
  if (value) localStorage.setItem(TOKEN, value)
  else localStorage.removeItem(TOKEN)
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<Envelope<T>> {
  const headers = new Headers(init.headers)
  headers.set("Accept", "application/json")
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json")
  }
  headers.set("X-Lizx-Session", sessionId())
  const token = authToken()
  if (token) headers.set("Authorization", `Bearer ${token}`)
  const response = await fetch(path, { ...init, headers })
  const body = (await response.json().catch(() => ({}))) as Envelope<T> & { error?: string }
  if (!response.ok) {
    throw new ApiError(body.error || "The desk didn't answer", response.status)
  }
  return body
}
