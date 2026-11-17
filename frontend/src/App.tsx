import { useEffect, useRef, useState, type FormEvent } from 'react'
import ReportView from './ReportView'
import { loadReport, pollScan, session, startScan, type Job, type Report } from './report'

export default function App() {
  const [token, setToken] = useState<string | null>(null)
  const [publicScanning, setPublicScanning] = useState(false)
  const [url, setUrl] = useState('')
  const [job, setJob] = useState<Job | null>(null)
  const [report, setReport] = useState<Report | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [pollError, setPollError] = useState<string | null>(null)
  const [starting, setStarting] = useState(false)
  const [retry, setRetry] = useState(0)
  const reportHeading = useRef<HTMLDivElement>(null)
  const busy = starting || job?.status === 'queued' || job?.status === 'running'

  useEffect(() => {
    const controller = new AbortController()
    session(controller.signal).then(value => { setToken(value.token); setPublicScanning(value.publicScanning) }).catch(reason => {
      if (!controller.signal.aborted) setError(`Cannot connect to the backend. ${String(reason)}`)
    })
    return () => controller.abort()
  }, [retry])

  useEffect(() => {
    if (pollError || !job || !['queued', 'running'].includes(job.status)) return
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>
    async function poll() {
      try {
        const next = await pollScan(job!.id, controller.signal)
        if (controller.signal.aborted) return
        if (next.status === 'completed' || next.status === 'partial') {
          const result = await loadReport(next.id, controller.signal)
          setReport(result)
          setJob(next)
          requestAnimationFrame(() => reportHeading.current?.focus())
        } else if (next.status === 'failed' || next.status === 'cancelled') {
          setJob(next)
          setError(next.error?.message ?? 'The scan stopped without a report.')
        } else {
          setJob(next)
          timer = setTimeout(poll, 500)
        }
      } catch (reason) {
        if (!controller.signal.aborted) {
          setPollError(`Could not retrieve scan progress. ${String(reason)}`)
        }
      }
    }
    timer = setTimeout(poll, 150)
    return () => { controller.abort(); clearTimeout(timer) }
  }, [job?.id, job?.status, pollError])

  async function scan(fixture?: 'mixed' | 'limited') {
    if (!token || busy) return
    setStarting(true)
    setError(null)
    try {
      const next = await startScan(token, fixture ? `https://github.com/graveyard-fixtures/${fixture}` : url, fixture)
      setJob(next)
      setReport(null)
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not start the scan.') }
    finally { setStarting(false) }
  }

  function submit(event: FormEvent) { event.preventDefault(); void scan() }

  return <>
    <a href="#main" className="skip-link">Skip to content</a>
    <header className="site-header"><a href="#main" className="wordmark"><span aria-hidden="true">✦</span> GRAVEYARD</a>
      <span className="local-status"><span className={token ? 'status-dot connected' : 'status-dot'} />
        {token ? 'Local backend connected' : 'Connecting to local backend'}</span></header>
    <main id="main">
      <section className="hero" aria-labelledby="hero-title">
        <div><p className="eyebrow">A field guide to forgotten code</p>
          <h1 id="hero-title">Some code has<br /><em>unfinished stories.</em></h1>
          <p className="hero-description">Uncover quiet files, lingering notes, and the people behind the commits.
            Follow the evidence. Decide what deserves a second look.</p>
        </div>
        <div className="grave-art" aria-hidden="true"><div className="moon" /><div className="grave small-grave">Ⅰ</div>
          <div className="grave main-grave"><span>✦</span><b>git log</b><i>history remembers</i></div>
          <div className="grave far-grave">Ⅱ</div><div className="ground" /></div>
      </section>
      <section className="intake panel" aria-labelledby="scan-title">
        <div className="section-heading"><div><p className="eyebrow">Begin an investigation</p>
          <h2 id="scan-title">Open the gates</h2></div><span className="badge">{publicScanning ? 'Public GitHub scanning' : 'Trusted fixtures only'}</span></div>
        <form onSubmit={submit}><label htmlFor="repository-url">GitHub repository URL</label>
          <div className="url-row"><input id="repository-url" type="url" value={url} required maxLength={2048}
            placeholder="https://github.com/owner/repository" onChange={event => setUrl(event.target.value)}
            aria-describedby="scan-boundary" /><button type="submit" disabled={!token || busy || !publicScanning}>Check repository →</button></div>
        </form>
        <p id="scan-boundary" className="muted">{publicScanning
          ? 'Scan a public GitHub repository in the restricted worker, or explore a local demo.'
          : 'Public scans are disabled. The Fedora worker requires opt-in and a successful isolation check. The demos run locally.'}</p>
        <div className="demo-row"><button className="secondary" disabled={!token || busy} onClick={() => void scan('mixed')}>Explore mixed-language demo</button>
          <button className="quiet" disabled={!token || busy} onClick={() => void scan('limited')}>Try incomplete history →</button></div>
        {busy && !pollError && <div className="progress" role="status" aria-live="polite"><progress aria-label="Scan in progress" />
          <span>{job?.phase ?? 'Starting investigation…'}</span></div>}
        {pollError && <div className="error" role="alert"><p>{pollError}</p>
          <button className="secondary" onClick={() => setPollError(null)}>Retry status check</button>
          <button className="quiet" onClick={() => { setJob(null); setPollError(null) }}>Stop following scan</button>
        </div>}
        {error && <div className="error" role="alert"><strong>Unable to continue</strong><p>{error}</p>
          {!token && <button className="secondary" onClick={() => { setError(null); setRetry(value => value + 1) }}>Reconnect</button>}</div>}
      </section>
      {report ? <div ref={reportHeading} tabIndex={-1} aria-label="Scan report"><ReportView key={report.run_id} report={report} /></div> :
        <section className="welcome" aria-labelledby="welcome-title"><p className="eyebrow">Signals with their evidence attached</p>
          <h2 id="welcome-title">An investigation, not a verdict.</h2>
          <div className="welcome-grid"><article><span>01 / HISTORY</span><h3>Read the past</h3>
            <p>See observed file inactivity and contribution patterns at one pinned commit.</p></article>
            <article><span>02 / CONTEXT</span><h3>Know the limits</h3><p>Shallow history, unsupported checks, and uncertain identities stay visible.</p></article>
            <article><span>03 / EVIDENCE</span><h3>Take it with you</h3><p>Inspect each finding and export the same structured JSON report.</p></article></div>
        </section>}
    </main>
    <footer><span className="wordmark">✦ GRAVEYARD</span><p>Local-first. Evidence-led. No repository code is executed.</p>
      <a href="/api/report-schema" target="_blank" rel="noreferrer">Report schema ↗</a></footer>
  </>
}
