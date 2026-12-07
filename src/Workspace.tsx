import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type MouseEvent, type ReactNode } from 'react'
import { ArrowLeft, ArrowRight, ArrowUpRight, Compass, History, Mail, Search, UserRound } from 'lucide-react'
import { Brand } from './Landing'
import { categories, createClient, loadFounders, type Category, type Client, type Draft, type DraftPreview, type Fact, type Founder, type Match, type OutreachTemplate, type Profile, type Session } from './api'

function PageIntro({ title, children }: { title: string; children?: ReactNode }) {
  return <div className="page-intro"><h1>{title}</h1>{children && <p>{children}</p>}</div>
}

function ErrorText({ error }: { error: string }) {
  return error ? <p className="message-error" role="alert">{error}</p> : null
}

function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Something went wrong. Try again.'
}

function useResource<T>(api: Client, load: (api: Client, signal: AbortSignal) => Promise<T>) {
  const [state, setState] = useState<{ data?: T; error: string }>({ error: '' })
  useEffect(() => {
    const controller = new AbortController()
    setState({ error: '' })
    load(api, controller.signal).then(data => {
      if (!controller.signal.aborted) setState({ data, error: '' })
    }, error => {
      if (!controller.signal.aborted) setState({ error: errorMessage(error) })
    })
    return () => controller.abort()
  }, [api, load])
  return state
}

const publicApi = createClient()

function SignIn({ onSignIn, expired }: { onSignIn: (session: Session) => void; expired: boolean }) {
  const [register, setRegister] = useState(!expired)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    const body = { email: fields.get('email'), password: fields.get('password'),
      ...(register ? { display_name: fields.get('display_name') } : {}) }
    setBusy(true)
    setError('')
    try {
      onSignIn(await publicApi<Session>(register ? '/auth/register' : '/auth/login', { method: 'POST', body }))
    } catch (error) {
      setError(errorMessage(error))
    } finally {
      setBusy(false)
    }
  }
  return <><PageIntro title={register ? 'Create your account' : 'Sign in to Introd'}>
    {expired ? 'Sign in again to reopen your saved profile and drafts.' : 'Save your profile and drafts in your workspace.'}
  </PageIntro><form className="work-panel account-form" onSubmit={submit}>
    {register && <label>Name<input name="display_name" autoComplete="name" maxLength={200} required /></label>}
    <label>Email<input name="email" type="email" autoComplete="username" maxLength={254} required /></label>
    <label>Password<input name="password" type="password" autoComplete={register ? 'new-password' : 'current-password'}
      minLength={register ? 12 : 1} maxLength={128} required /></label>
    {register && <p className="coverage">Use at least 12 characters.</p>}
    <ErrorText error={error} />
    <div className="work-actions">
      <button className="button button-primary" disabled={busy}>{busy ? 'Please wait…' : register ? 'Create account' : 'Sign in'}</button>
      <button type="button" className="text-link" disabled={busy} onClick={() => { setRegister(!register); setError('') }}>
        {register ? 'Already have an account? Sign in' : 'Create an account'}</button>
    </div>
  </form></>
}

const loadProfile = (api: Client, signal: AbortSignal) => api<Profile>('/profile', { signal })

function FactEditor({ fact, onChange, onRemove }: { fact: Fact; onChange: (fact: Fact) => void; onRemove: () => void }) {
  return <div className="fact-editor">
    <label>Category<select value={fact.category} onChange={event => onChange({ ...fact, category: event.target.value as Category })}>
      {Object.entries(categories).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
    </select></label>
    <label>{fact.origin === 'resume' ? 'Resume fact' : fact.origin === 'pasted' ? 'Extracted fact' : 'Profile fact'}
      <input value={fact.text} maxLength={500} onChange={event => onChange({ ...fact, text: event.target.value })} />
    </label>
    <button type="button" className="text-link" onClick={onRemove}>Remove</button>
  </div>
}

function ProfileEditor({ api, profile, onSaved }: { api: Client; profile: Profile; onSaved: (profile: Profile) => void }) {
  const [facts, setFacts] = useState<Fact[]>(profile.facts)
  const [background, setBackground] = useState('')
  const [extracted, setExtracted] = useState('')
  const [resume, setResume] = useState<File>()
  const [useAi, setUseAi] = useState(false)
  const [extractionMessage, setExtractionMessage] = useState('')
  const [review, setReview] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function preview(file?: File) {
    setError('')
    setBusy(true)
    try {
      if (file) {
        const body = new FormData()
        body.set('file', file)
        body.set('use_ai', String(useAi))
        const result = await api<{ facts: Fact[]; extracted_text: string; extraction_method?: 'ai' | 'local'; message?: string }>(
          '/profile/resume/preview', { method: 'POST', body })
        setExtracted(result.extracted_text)
        setUseAi(false)
        setExtractionMessage(result.message ?? (result.extraction_method === 'ai' ? 'AI-assisted resume extraction' : 'Local resume extraction'))
        setFacts(current => [...current.filter(fact => fact.origin !== 'resume'), ...result.facts].slice(0, 80))
      } else if (background.trim()) {
        const result = await api<{ facts: Fact[] }>('/profile/preview', { method: 'POST', body: { background } })
        setFacts(current => [...current.filter(fact => fact.origin !== 'pasted'), ...result.facts].slice(0, 80))
      }
      setReview(true)
    } catch (error) {
      setError(errorMessage(error))
    } finally {
      setBusy(false)
    }
  }
  async function save() {
    setError('')
    setBusy(true)
    try {
      onSaved(await api<Profile>('/profile', { method: 'PUT', body: { expected_revision: profile.revision,
        facts: facts.filter(fact => fact.text.trim()) } }))
    } catch (error) {
      setError(errorMessage(error))
    } finally {
      setBusy(false)
    }
  }
  const addFact = (category: Category = 'project', text = '') => setFacts(current =>
    [...current, { id: crypto.randomUUID(), category, text, origin: 'manual' as const }].slice(0, 80))
  return <><PageIntro title={review ? 'Review your profile' : 'Your background'}>
    {review ? 'Confirm the facts Introd can use to find a match.' : 'Upload your resume or add your background.'}
  </PageIntro><section className="work-panel profile-form">
    <ErrorText error={error} />
    {!review ? <>
      <label>Resume PDF<input type="file" accept="application/pdf,.pdf" disabled={busy}
        onChange={event => { setResume(event.currentTarget.files?.[0]); setUseAi(false) }} /></label>
      <p className="coverage">Text-based PDF, up to 2 MB and 10 pages.</p>
      <div className="resume-choice">
        <label><input type="checkbox" checked={useAi} disabled={busy} aria-describedby="ai-resume-description"
          onChange={event => setUseAi(event.currentTarget.checked)} /> Use AI to read my resume</label>
        <p className="coverage" id="ai-resume-description">This sends extracted resume text to Groq after removing recognised email addresses, phone numbers and links. The text can still contain names and work history.</p>
      </div>
      {resume && <p className="coverage">Selected file: {resume.name}</p>}
      <div className="work-actions"><button className="button button-primary" disabled={busy || !resume}
        onClick={() => void preview(resume)}>{busy ? 'Reading…' : 'Extract resume facts'} <ArrowRight size={17} /></button></div>
      <label>Paste your background<textarea rows={6} maxLength={16000} value={background} onChange={event => setBackground(event.target.value)}
        placeholder={'Skills: Python, payment reconciliation\nInterests: Fintech\nProjects: Built a payment tracker'} /></label>
      <div className="work-actions"><button className="button button-primary" disabled={busy} onClick={() => void preview()}>
        {busy ? 'Reading background…' : background.trim() ? 'Review my profile' : 'Add or edit facts'} <ArrowRight size={17} /></button></div>
    </> : <>
      {extractionMessage && <p className="notice" role="status">{extractionMessage}</p>}
      {extracted && <details><summary>Extracted resume text</summary><p className="message-body">{extracted}</p></details>}
      {!facts.length && <p className="notice">Add a project, skill or interest to start matching founders.</p>}
      {facts.map((fact, index) => ({ fact, index })).sort((a, b) =>
        Object.keys(categories).indexOf(a.fact.category) - Object.keys(categories).indexOf(b.fact.category)
      ).map(({ fact, index }) => <FactEditor key={fact.id ?? index} fact={fact}
        onChange={next => setFacts(current => current.map((item, position) => position === index ? next : item))}
        onRemove={() => setFacts(current => current.filter((_, position) => position !== index))} />)}
      <div className="work-actions">
        <button className="button button-outline" disabled={busy} onClick={() => setReview(false)}>Back to intake</button>
        <button className="button button-outline" disabled={busy || facts.length >= 80} onClick={() => addFact()}>Add fact</button>
        <button className="button button-primary" disabled={busy || !facts.some(fact => fact.text.trim())} onClick={() => void save()}>
          {busy ? 'Saving…' : 'Save and find founders'} <ArrowRight size={17} /></button>
      </div>
    </>}
  </section></>
}

const pageSize = 12
const loadDirectory = async (api: Client, signal: AbortSignal) => {
  const [founders, matches] = await Promise.all([
    loadFounders(api, signal), api<{ items: Match[] }>('/matches?limit=300', { signal }),
  ])
  return { founders, matches: matches.items }
}

function FounderList({ api, profile }: { api: Client; profile: Profile }) {
  const { data, error } = useResource(api, loadDirectory)
  const filters = new URLSearchParams(window.location.search)
  const [query, setQuery] = useState(filters.get('q') ?? '')
  const [sector, setSector] = useState(filters.get('sector') ?? '')
  const [matchedOnly, setMatchedOnly] = useState(filters.get('view') !== 'all')
  const [page, setPage] = useState(Math.max(1, Number.parseInt(filters.get('page') ?? '', 10) || 1))
  const matches = new Map(data?.matches.map(match => [match.founder.id, match]))
  const sectors = [...new Set(data?.founders.flatMap(founder => founder.company.sectors))].sort()
  const hasMatches = Boolean(data?.matches.length)
  const results = ((matchedOnly && hasMatches ? data?.matches.map(match => match.founder) : data?.founders) ?? [])
    .filter(founder => (!sector || founder.company.sectors.includes(sector)) &&
      `${founder.name} ${founder.company.name}`.toLowerCase().includes(query.trim().toLowerCase()))
  const totalPages = Math.max(1, Math.ceil(results.length / pageSize))
  const currentPage = Math.min(page, totalPages)
  function updateFilters(nextQuery: string, nextSector: string, nextMatchedOnly: boolean, nextPage = 1) {
    const params = new URLSearchParams()
    if (nextQuery) params.set('q', nextQuery)
    if (nextSector) params.set('sector', nextSector)
    if (!nextMatchedOnly) params.set('view', 'all')
    if (nextPage > 1) params.set('page', String(nextPage))
    window.history.replaceState(null, '', params.size ? `/founders?${params}` : '/founders')
    setQuery(nextQuery)
    setSector(nextSector)
    setMatchedOnly(nextMatchedOnly)
    setPage(nextPage)
  }
  return <><PageIntro title="Founder directory">Explore founders and startups in India.</PageIntro>
    <ErrorText error={error} />
    {!data && !error && <p role="status">Loading founders…</p>}
    {data && <>
      {!profile.facts.length && <p className="notice"><a href="/profile">Add your background</a> to get ranked recommendations.</p>}
      {profile.facts.length > 0 && !hasMatches && <p className="notice">No supported matches yet. <a href="/profile">Edit your skills or interests</a>, or explore the directory below.</p>}
      <section className="work-panel">
        <div className="filters">
          <label><span>Search</span><div className="search-field"><Search size={18} /><input type="search" value={query} placeholder="Founder or startup" onChange={event => updateFilters(event.target.value, sector, matchedOnly)} /></div></label>
          <label>Sector<select value={sector} onChange={event => updateFilters(query, event.target.value, matchedOnly)}>
            <option value="">All sectors</option>{sectors.map(item => <option key={item}>{item}</option>)}
          </select></label>
          {hasMatches && <label>View<select value={matchedOnly ? 'matches' : 'all'} onChange={event => updateFilters(query, sector, event.target.value === 'matches')}>
            <option value="matches">My matches</option><option value="all">All founders</option></select></label>}
        </div>
        <p className="result-count" aria-live="polite">{results.length} {results.length === 1 ? 'founder' : 'founders'}</p>
        {results.length ? <ul className="directory-list">{results.slice((currentPage - 1) * pageSize, currentPage * pageSize).map(founder =>
          <li key={founder.id}><a href={`/founders/${founder.id}?${new URLSearchParams({ return: window.location.search })}`}>
            <span className="person-avatar" aria-hidden="true">{founder.name.split(' ').slice(0, 2).map(word => word[0]).join('')}</span>
            <span><strong>{founder.name}</strong><small>{founder.role} · {founder.company.name} · {founder.company.location}</small>
              {matches.has(founder.id) && <span className="row-reason">{matches.get(founder.id)?.reason}</span>}</span><ArrowRight size={18} />
          </a></li>)}</ul> : <div className="empty-state"><p>No founders match these filters.</p>
            <button className="button button-outline" onClick={() => updateFilters('', '', matchedOnly)}>Clear filters</button></div>}
        {totalPages > 1 && <nav className="pagination" aria-label="Founder pages">
          <button className="button button-outline" disabled={currentPage === 1} onClick={() => updateFilters(query, sector, matchedOnly, currentPage - 1)}>Previous</button>
          <span>Page {currentPage} of {totalPages}</span>
          <button className="button button-outline" disabled={currentPage === totalPages} onClick={() => updateFilters(query, sector, matchedOnly, currentPage + 1)}>Next</button>
        </nav>}
      </section>
    </>}
  </>
}

function FounderDetail({ api, id, profile }: { api: Client; id: string; profile: Profile }) {
  const load = useCallback(async (api: Client, signal: AbortSignal) => {
    const [founder, matches] = await Promise.all([
      api<Founder>(`/founders/${encodeURIComponent(id)}`, { signal }), api<{ items: Match[] }>('/matches?limit=300', { signal }),
    ])
    return { founder, match: matches.items.find(match => match.founder.id === id) }
  }, [id])
  const { data, error } = useResource(api, load)
  const back = new URLSearchParams(window.location.search).get('return') ?? ''
  if (!data) return <><ErrorText error={error} />{!error && <p role="status">Loading founder…</p>}</>
  const { founder, match } = data
  const company = founder.company
  return <>
    <a className="text-link back-link" href={`/founders${back.startsWith('?') ? back : ''}`}><ArrowLeft size={17} /> Back to founders</a>
    <PageIntro title={founder.name}>{founder.role} · {company.name} · {company.location}</PageIntro>
    <section className="work-panel">
      <h2>Why this founder</h2>
      <p>{match?.reason ?? (profile.facts.length ? 'Your profile has no supported match for this founder.' : 'Add your background to see why this founder may be relevant.')}</p>
      {!founder.active_confirmed && <p className="coverage">Current founder or company status is unconfirmed in the directory.</p>}
      <h2>Company background</h2>
      <dl className="detail-list">
        <div><dt>Startup</dt><dd>{company.name}</dd></div>
        {!!company.sectors.length && <div><dt>Listed focus</dt><dd>{company.sectors.join(', ')}</dd></div>}
        {company.founded_year && <div><dt>Founded</dt><dd>{company.founded_year}</dd></div>}
        {company.accelerator_batch && <div><dt>YC batch</dt><dd>{company.accelerator_batch}</dd></div>}
      </dl>
      <p>{founder.background || 'The source lists the founder’s current role and company.'}</p>
      <a className="text-link" href={founder.source_url} target="_blank" rel="noreferrer">View company source <ArrowUpRight size={15} /></a>
      <div className="work-actions">{match ?
        <a className="button button-primary" href={`/draft/${id}`}>Draft an introduction <ArrowRight size={18} /></a> :
        <a className="button button-outline" href="/profile">{profile.facts.length ? 'Edit your background' : 'Add your background'} <ArrowRight size={18} /></a>}
      </div>
    </section>
  </>
}

function Composer({ api, id, profile }: { api: Client; id: string; profile: Profile }) {
  const draftId = new URLSearchParams(window.location.search).get('saved')
  const load = useCallback(async (api: Client, signal: AbortSignal) => {
    const [founder, draft] = await Promise.all([
      api<Founder>(`/founders/${encodeURIComponent(id)}`, { signal }),
      draftId ? api<Draft>(`/drafts/${encodeURIComponent(draftId)}`, { signal }) :
        api<{ items: Draft[] }>(`/drafts?founder_id=${encodeURIComponent(id)}&limit=1`, { signal }).then(result => result.items[0]),
    ])
    if (draft && draft.founder_id !== founder.id) throw new Error('This draft is unavailable for the selected founder.')
    return { founder, draft }
  }, [id, draftId])
  const { data, error } = useResource(api, load)
  if (!data) return <><ErrorText error={error} />{!error && <p role="status">Loading draft…</p>}</>
  return <DraftEditor api={api} founder={data.founder} initial={data.draft} profile={profile} />
}

const loadTemplates = (api: Client, signal: AbortSignal) => api<{ items: OutreachTemplate[] }>('/draft-templates', { signal })

function TemplatePicker({ api, founder, profile, unsaved, onCreated, onCancel }: {
  api: Client; founder: Founder; profile: Profile; unsaved: boolean
  onCreated: (draft: Draft) => void; onCancel?: () => void
}) {
  const { data, error: loadError } = useResource(api, loadTemplates)
  const [selected, setSelected] = useState('project-led')
  const [preview, setPreview] = useState<DraftPreview>()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const template = data?.items.find(item => item.id === selected)
  async function apply(create: boolean) {
    setBusy(true)
    setError('')
    const body = { founder_id: founder.id, expected_profile_revision: profile.revision, template_id: selected }
    try {
      if (create) onCreated(await api<Draft>('/drafts', { method: 'POST', body }))
      else setPreview(await api<DraftPreview>('/drafts/preview', { method: 'POST', body }))
    } catch (reason) {
      setError(errorMessage(reason))
    } finally {
      setBusy(false)
    }
  }
  return <section className="work-panel template-picker">
    <ErrorText error={loadError || error} />
    {!data && !loadError && <p role="status">Loading templates…</p>}
    {data && <><label>Outreach template<select value={selected} disabled={busy} onChange={event => {
      setSelected(event.currentTarget.value); setPreview(undefined); setError('')
    }}>{data.items.map(item => <option key={item.id} value={item.id}>{item.label}</option>)}</select></label>
      {template && <p>{template.description}</p>}
      {unsaved && <p className="notice">Your current draft has unsaved edits. Go back and save them before creating another draft.</p>}
      {preview && <div className="template-preview"><h2>{preview.subject}</h2><p className="message-body">{preview.body}</p></div>}
      <div className="work-actions">
        <button className="button button-outline" disabled={busy || !template} onClick={() => void apply(false)}>Preview template</button>
        <button className="button button-primary" disabled={busy || !preview || unsaved} onClick={() => void apply(true)}>Create draft <ArrowRight size={17} /></button>
        {onCancel && <button className="text-link" disabled={busy} onClick={onCancel}>Back to draft</button>}
      </div>
    </>}
  </section>
}

function DraftEditor({ api, founder, initial, profile }: { api: Client; founder: Founder; initial?: Draft; profile: Profile }) {
  const [draft, setDraft] = useState(initial)
  const [subject, setSubject] = useState(initial?.subject ?? '')
  const [body, setBody] = useState(initial?.body ?? '')
  const [feedback, setFeedback] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [review, setReview] = useState(false)
  const [choosingTemplate, setChoosingTemplate] = useState(!initial)
  const dialog = useRef<HTMLDialogElement>(null)
  const send = useRef<HTMLButtonElement>(null)
  function useTemplate(created: Draft) {
    setError('')
    setDraft(created)
    setSubject(created.subject)
    setBody(created.body)
    setFeedback('')
    setChoosingTemplate(false)
  }
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!draft) return
    setError('')
    setBusy(true)
    try {
      const updated = await api<Draft>(`/drafts/${draft.id}`, { method: 'PATCH',
        body: { subject, body, expected_revision: draft.revision } })
      setDraft(updated)
      setFeedback('Draft saved.')
    } catch (error) {
      setError(errorMessage(error))
    } finally {
      setBusy(false)
    }
  }
  const valid = Boolean(subject.trim() && body.trim())
  return <>
    <a className="text-link back-link" href={`/founders/${founder.id}`}><ArrowLeft size={17} /> Founder profile</a>
    <PageIntro title={review ? 'Review your introduction' : 'Draft an introduction'}>{founder.name} at {founder.company.name}</PageIntro>
    <ErrorText error={error} />
    {choosingTemplate || !draft ?
      <TemplatePicker api={api} founder={founder} profile={profile} onCreated={useTemplate}
        unsaved={!!draft && (subject !== draft.subject || body !== draft.body)}
        onCancel={draft ? () => setChoosingTemplate(false) : undefined} /> :
      review ? <section className="work-panel">
        <h2>{subject}</h2><p className="message-body">{body}</p>
        {subject !== draft.subject || body !== draft.body ? <p className="notice">You have unsaved edits. Return to the editor to save them.</p> : null}
        <div className="work-actions"><button className="button button-outline" onClick={() => setReview(false)}>Back to editing</button>
          <button ref={send} className="button button-primary" onClick={() => dialog.current?.showModal()}>Send email <Mail size={17} /></button></div>
      </section> : <div className="composer-layout">
        <form className="work-panel composer" onSubmit={save}>
          <label>Subject<input required value={subject} maxLength={170} disabled={busy} onChange={event => { setSubject(event.target.value); setFeedback('') }} /></label>
          <label>Message<textarea required rows={12} maxLength={6000} disabled={busy} value={body} onChange={event => { setBody(event.target.value); setFeedback('') }} /></label>
          {feedback && <p className="saved-message" role="status">{feedback}</p>}
          <div className="work-actions"><button className="button button-outline" type="submit" disabled={!valid || busy}>{busy ? 'Saving…' : 'Save draft'}</button>
            <button className="button button-outline" type="button" disabled={busy} onClick={() => setChoosingTemplate(true)}>Choose another template</button>
            <button className="button button-primary" type="button" disabled={!valid || busy} onClick={() => setReview(true)}>Review email <ArrowRight size={17} /></button></div>
        </form>
        <aside className="work-panel composer-evidence"><h2>Match context</h2>{draft.evidence.map(item => <p key={item.reason}>{item.reason}</p>)}
          <a className="text-link" href={founder.source_url} target="_blank" rel="noreferrer">Company source <ArrowUpRight size={15} /></a></aside>
      </div>}
    <dialog ref={dialog} className="work-panel send-dialog" aria-labelledby="send-title" onClose={() => send.current?.focus()}>
      <h2 id="send-title">Email sending is unavailable</h2>
      <p>This feature is not operational in this MVP.</p>
      <form method="dialog"><button className="button button-primary" autoFocus>Close</button></form>
    </dialog>
  </>
}

const loadDrafts = async (api: Client, signal: AbortSignal) => {
  const [drafts, founders] = await Promise.all([api<{ items: Draft[] }>('/drafts?limit=100', { signal }), loadFounders(api, signal)])
  return { drafts: drafts.items, founders: new Map(founders.map(founder => [founder.id, founder])) }
}

function HistoryList({ api }: { api: Client }) {
  const { data, error } = useResource(api, loadDrafts)
  return <><PageIntro title="Saved drafts">Reopen and edit your introductions.</PageIntro><ErrorText error={error} />
    {!data && !error && <p role="status">Loading drafts…</p>}
    {data && <section className="work-panel">{data.drafts.length ? data.drafts.map(draft =>
      <details className="activity" key={draft.id}><summary><span><strong>{draft.subject}</strong>
        <small>{data.founders.get(draft.founder_id)?.name ?? 'Founder'} · {new Date(draft.updated_at).toLocaleString()}</small>
      </span><span className="outcome-label">Draft</span></summary>
        <p className="message-body">{draft.body}</p><a className="text-link" href={`/draft/${draft.founder_id}?saved=${draft.id}`}>Open draft <ArrowRight size={16} /></a>
      </details>) : <div className="empty-state"><History size={24} /><h2>No drafts yet</h2><p>Your saved introductions will appear here.</p>
        <a className="button button-primary" href="/founders">Explore founders <ArrowRight size={17} /></a></div>}</section>}
  </>
}

export function Workspace() {
  const [route, setRoute] = useState(() => window.location.pathname + window.location.search)
  const [session, setSession] = useState<Session | null>(null)
  const [expired, setExpired] = useState(false)
  const [logoutError, setLogoutError] = useState('')
  const onExpired = useCallback(() => { setExpired(true); setSession(null) }, [])
  const api = useMemo(() => createClient(session?.access_token, onExpired), [session, onExpired])
  function navigate(path: string) {
    window.history.pushState(null, '', path)
    setRoute(path)
    window.scrollTo(0, 0)
  }
  useEffect(() => {
    const sync = () => setRoute(window.location.pathname + window.location.search)
    window.addEventListener('popstate', sync)
    return () => window.removeEventListener('popstate', sync)
  }, [])
  useEffect(() => {
    if (!session) return
    const timeout = window.setTimeout(onExpired, session.expires_in * 1000)
    return () => window.clearTimeout(timeout)
  }, [session, onExpired])

  async function signOut() {
    setLogoutError('')
    try {
      await api('/auth/logout', { method: 'POST' })
      setSession(null)
      setExpired(true)
    } catch (error) {
      setLogoutError(errorMessage(error))
    }
  }

  function onLink(event: MouseEvent<HTMLDivElement>) {
    const link = (event.target as HTMLElement).closest('a')
    if (!link || event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey ||
        event.altKey || link.target || link.origin !== window.location.origin || link.pathname === '/' ||
        !/^\/(profile|founders|draft|outreach)(\/|$)/.test(link.pathname)) return
    event.preventDefault()
    navigate(link.pathname + link.search)
  }

  return <div className="workspace" onClick={onLink}>
    <header className="site-header"><div className="container header-inner"><Brand />
      {session && <button type="button" className="text-link" onClick={() => void signOut()}>Sign out</button>}
    </div></header>
    <div className="container workspace-layout">
      <nav className="workspace-nav" aria-label="Workspace">{session && [
        { label: 'Founders', path: 'founders', icon: Compass },
        { label: 'Outreach', path: 'outreach', icon: Mail },
        { label: 'My profile', path: 'profile', icon: UserRound },
      ].map(({ label, path, icon: Icon }) => <a href={`/${path}`} key={path}
        aria-current={route.split(/[/?]/)[1] === path ? 'page' : undefined}><Icon size={19} /> {label}</a>)}</nav>
      <main className="workspace-main" id="main-content" tabIndex={-1}>
        <ErrorText error={logoutError} />
        {session ? <SignedInWorkspace key={session.user.id} api={api} route={route} navigate={navigate} /> :
          <SignIn key={String(expired)} expired={expired} onSignIn={next => {
            setExpired(false)
            setSession(next)
            if (!next.user.profile_complete && route !== '/profile') navigate('/profile')
          }} />}
      </main>
    </div>
  </div>
}

function SignedInWorkspace({ api, route, navigate }: { api: Client; route: string; navigate: (path: string) => void }) {
  const { data, error } = useResource(api, loadProfile)
  const [saved, setSaved] = useState<Profile>()
  const profile = saved ?? data
  const [, section, id] = route.split('?')[0].split('/')
  if (!profile) return error ? <ErrorText error={error} /> : <p role="status">Loading your workspace…</p>
  if (section === 'profile') return <ProfileEditor api={api} profile={profile} onSaved={value => {
    setSaved(value)
    navigate('/founders')
  }} />
  if (section === 'founders' && !id) return <FounderList api={api} profile={profile} />
  if (section === 'founders' && id) return <FounderDetail key={id} api={api} id={id} profile={profile} />
  if (section === 'draft' && id) return <Composer key={route} api={api} id={id} profile={profile} />
  if (section === 'outreach') return <HistoryList api={api} />
  return <PageIntro title="Page unavailable"><a href="/founders">Return to the founder directory</a></PageIntro>
}
