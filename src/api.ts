export type Account = { id: string; display_name: string; profile_complete: boolean }
export type Session = { access_token: string; expires_in: number; user: Account }
export const categories = {
  project: 'Project', skill: 'Skill', interest: 'Interest', education: 'Education',
  employer: 'Past employer', role: 'Target role', location: 'Preferred location', portfolio: 'Portfolio',
}
export type Category = keyof typeof categories
export type Fact = { id?: string; category: Category; text: string; origin: 'manual' | 'pasted' | 'resume' }
export type Profile = { revision: number; facts: Fact[] }
export type Founder = {
  id: string; name: string; role: string; profile_url: string | null; background: string | null
  source_url: string; active_confirmed: boolean
  company: { name: string; location: string; sectors: string[]; website: string | null; founded_year: number | null; accelerator_batch: string | null }
}
export type Evidence = { reason: string; candidate_text: string; directory_value: string; source_url: string }
export type Match = { founder: Founder; score: number; reason: string; evidence: Evidence[] }
export type Draft = {
  id: string; founder_id: string; subject: string; body: string; revision: number
  updated_at: string; evidence: Evidence[]; generator: string
}
export type OutreachTemplate = { id: string; label: string; description: string }
export type DraftPreview = Pick<Draft, 'subject' | 'body' | 'evidence' | 'generator'>
export type Client = <T>(path: string, options?: { method?: string; body?: unknown; signal?: AbortSignal }) => Promise<T>

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message) }
}

const configured = (import.meta as ImportMeta & { env: { VITE_API_BASE_URL?: string } }).env.VITE_API_BASE_URL
const apiBase = (configured ?? 'http://127.0.0.1:8000').replace(/\/+$/, '').replace(/\/api\/v1$/, '') + '/api/v1'

export function createClient(token?: string, onExpired?: () => void): Client {
  return async function request<T>(path: string, { method = 'GET', body, signal }: Parameters<Client>[1] = {}) {
    const headers = new Headers()
    if (token) headers.set('Authorization', `Bearer ${token}`)
    const multipart = body instanceof FormData
    if (body !== undefined && !multipart) headers.set('Content-Type', 'application/json')
    let response: Response
    try {
      response = await fetch(apiBase + path, {
        method, headers, signal, body: multipart ? body : body === undefined ? undefined : JSON.stringify(body),
      })
    } catch (error) {
      if (signal?.aborted) throw error
      throw new Error('Could not reach Introd. Check your connection and try again.')
    }
    if (!response.ok) {
      const issue = await response.json().catch(() => null) as { message?: string; fields?: {message: string}[] } | null
      if (token && response.status === 401) onExpired?.()
      throw new ApiError(response.status, issue?.fields?.[0]?.message ?? issue?.message ?? 'The request failed. Try again.')
    }
    return response.status === 204 ? undefined as T : response.json() as Promise<T>
  }
}

export async function loadFounders(api: Client, signal: AbortSignal) {
  const founders: Founder[] = []
  let cursor: string | null = null
  do {
    const params = new URLSearchParams({ limit: '100' })
    if (cursor) params.set('cursor', cursor)
    const page: { items: Founder[]; next_cursor: string | null } = await api(`/founders?${params}`, { signal })
    founders.push(...page.items)
    cursor = page.next_cursor
  } while (cursor)
  return founders
}
