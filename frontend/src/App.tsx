import { useEffect, useRef, useState, type FormEvent } from 'react'
import FieldGuide from './FieldGuide'
import Icon from './Icons'
import ReportView from './ReportView'
import {
  fixtureReportUrl, loadFixtureReport, loadReport, pollScan, session, startScan,
  type Fixture, type Job, type Report,
} from './report'

const showcase = import.meta.env.MODE === 'showcase'
const cases: { fixture: Fixture; title: string; detail: string }[] = [
  { fixture: 'mixed', title: 'Mixed-language demo', detail: 'Find quiet files in a complete Git history.' },
  { fixture: 'limited', title: 'Incomplete history', detail: 'See what changes when earlier commits are missing.' },
]

export default function App() {
  const [token, setToken] = useState<string | null>(null)
  const [publicScanning, setPublicScanning] = useState(false)
  const [url, setUrl] = useState('')
  const [target, setTarget] = useState('')
  const [job, setJob] = useState<Job | null>(null)
  const [phases, setPhases] = useState<string[]>([])
  const [report, setReport] = useState<Report | null>(null)
  const [snapshot, setSnapshot] = useState<Fixture | null>(null)
  const [viewReport, setViewReport] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [pollError, setPollError] = useState<string | null>(null)
  const [starting, setStarting] = useState(false)
  const [retry, setRetry] = useState(0)
  const main = useRef<HTMLElement>(null)
  const consoleHeading = useRef<HTMLHeadingElement>(null)
  const busy = starting || job?.status === 'queued' || job?.status === 'running'
  const followingId = job?.status === 'queued' || job?.status === 'running' ? job.id : undefined
  const sessionState = showcase ? 'Interactive demo' : token ? 'Local workspace' : error ? 'Backend offline' : 'Connecting'
  const showReport = viewReport && report

  function focusMain() {
    requestAnimationFrame(() => { main.current?.focus({ preventScroll: true }); window.scrollTo(0, 0) })
  }
  function navigate(toReport: boolean, event?: React.MouseEvent<HTMLAnchorElement>) {
    event?.preventDefault()
    if (window.location.hash) {
      window.history.replaceState(window.history.state, '', window.location.pathname + window.location.search)
    }
    setViewReport(toReport)
    focusMain()
  }

  useEffect(() => {
    if (showcase) return
    const controller = new AbortController()
    session(controller.signal).then(value => {
      if (!controller.signal.aborted) { setToken(value.token); setPublicScanning(value.publicScanning) }
    }).catch(() => {
      if (!controller.signal.aborted) setError('The local backend is unreachable. Start the API and reconnect to investigate a repository.')
    })
    return () => controller.abort()
  }, [retry])

  useEffect(() => {
    if (!followingId || pollError) return
    const controller = new AbortController()
    let timer: ReturnType<typeof setTimeout>
    async function poll(id: string) {
      try {
        const next = await pollScan(id, controller.signal)
        if (controller.signal.aborted) return
        setPhases(old => old.at(-1) === next.phase ? old : [...old, next.phase])
        if (next.status === 'completed' || next.status === 'partial') {
          const result = await loadReport(id, controller.signal)
          if (controller.signal.aborted) return
          setReport(result)
          setViewReport(true)
          focusMain()
        } else if (next.status === 'failed' || next.status === 'cancelled') {
          setError(next.error?.message ?? 'The investigation stopped before a report was available.')
        } else {
          timer = setTimeout(() => void poll(id), 500)
        }
        setJob(next)
      } catch (reason) {
        if (!controller.signal.aborted) setPollError(reason instanceof Error ? reason.message : 'Status check failed.')
      }
    }
    timer = setTimeout(() => void poll(followingId), 120)
    return () => { controller.abort(); clearTimeout(timer) }
  }, [followingId, pollError])

  async function scan(fixture?: Fixture) {
    if (busy) return
    if (showcase && fixture) {
      setStarting(true)
      setError(null)
      try {
        setReport(await loadFixtureReport(fixture))
        setSnapshot(fixture)
        navigate(true)
      } catch {
        setError('Could not open this saved report. Try opening the case again.')
      } finally {
        setStarting(false)
      }
      return
    }
    if (!token) return
    const repository = fixture ? `https://github.com/graveyard-fixtures/${fixture}` : url.trim()
    setStarting(true)
    setTarget(repository)
    setError(null)
    setJob(null)
    setPhases([])
    try {
      const next = await startScan(token, repository, fixture)
      setPhases([next.phase])
      setJob(next)
      setReport(null)
    } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not start the investigation.') }
    finally { setStarting(false) }
  }
  function submit(event: FormEvent) { event.preventDefault(); void scan() }
  const openGuide = (event: React.MouseEvent<HTMLAnchorElement>) => {
    if (!showReport) return
    event.preventDefault()
    setViewReport(false)
    requestAnimationFrame(() => document.getElementById('guide-heading')?.focus())
  }

  return <>
    <a href="#main" className="skip-link">Skip to content</a>
    <header className="site-header"><div className="header-inner">
      <a href="#main" className="wordmark" onClick={event => navigate(false, event)}><Icon name="gate" size={32}/>Graveyard</a>
      <nav aria-label="Primary" className="top-nav">
        <a href="#main" aria-current={!showReport ? 'page' : undefined} onClick={event => navigate(false, event)}>Case files</a>
        {report && <a href="#main" aria-current={showReport ? 'page' : undefined} onClick={event => navigate(true, event)}>Report</a>}
        <a href="#guide" onClick={openGuide}>Field guide</a>
      </nav>
      <span className="local-status"><i className={showcase || token ? 'connected' : ''}/>{sessionState}</span>
    </div></header>
    <main ref={main} id="main" tabIndex={-1}>
      {showReport ? <ReportView key={report.run_id} report={report} snapshotUrl={snapshot ? fixtureReportUrl(snapshot) : undefined}
        phases={job?.id === report.run_id ? phases : []}/> : <>
        <section className="hero" aria-labelledby="hero-title">
          <div className="hero-copy"><p className="eyebrow"><span className="dash"/>Git repository forensics</p>
            <h1 id="hero-title"><span>Unearth your</span><br/><em>codebase.</em></h1>
            <p className="intro">Walk a cemetery built from Git history. Find long-untouched files and follow the commit evidence to see what’s worth a closer look.</p>
            <a className="button primary hero-link" href="#console" onClick={() => requestAnimationFrame(() => consoleHeading.current?.focus({ preventScroll: true }))}>
              <Icon name="gate" size={20}/> Open a case
            </a>
          </div>
          <div className="engraving" aria-hidden="true">
            <img src={`${import.meta.env.BASE_URL}necropolis.webp`} width="1100" height="733" alt="" fetchPriority="high"/>
          </div>
        </section>
        <section className="console" id="console" aria-labelledby="console-title">
          <div className="console-intro">
            <h2 id="console-title" ref={consoleHeading} tabIndex={-1}>Choose a case</h2>
            <p className="muted">{showcase ? 'Explore two saved reports produced by the Graveyard analyzer.' : 'Run a live investigation on a synthetic repository.'}</p>
          </div>
          <div className="demo-row">{cases.map(({ fixture, title, detail }) => <button
            key={fixture} disabled={busy || (!showcase && !token)} onClick={() => void scan(fixture)}
            aria-label={fixture === 'mixed' ? 'Explore mixed-language demo' : undefined}>
            <span className="case-icon"><Icon name={fixture === 'mixed' ? 'tombstones' : 'branch'} size={24}/></span>
            <span><strong>{title}</strong><small>{detail}</small></span>
          </button>)}</div>
          {!showcase && <details className="scan-details" open={publicScanning || undefined}>
            <summary><Icon name="terminal" size={17}/> Scan a public repository</summary>
            <form onSubmit={submit}>
              <label htmlFor="repository-url">GitHub repository URL</label>
              <div className="url-row"><div className="url-input"><Icon name="link"/><input id="repository-url" type="url" value={url} required maxLength={2048} placeholder="https://github.com/owner/repository" onChange={event => setUrl(event.target.value)} aria-describedby="scan-boundary" disabled={!publicScanning}/></div>
              <button className="primary" type="submit" disabled={!token || busy || !publicScanning}>Investigate</button></div>
              <p id="scan-boundary" className="hint">{publicScanning ? 'Public repositories are analyzed in the restricted worker.' : 'Public scans are disabled. Enable the verified Fedora worker to use this option.'}</p>
            </form>
          </details>}
          {showcase && starting && <p role="status">Opening saved report…</p>}
          {!showcase && (busy || pollError) && <div className="progress-log"><p className="eyebrow"><Icon name="terminal"/>Session log</p><strong className="mono wrap">{target}</strong>
            <ol>{phases.slice(0, -1).map((phase, index) => <li key={index}>{phase}</li>)}</ol><p role="status">{pollError ? 'Following paused' : phases.at(-1) ?? 'Submitting repository…'}</p>
          </div>}
          {pollError && <div className="error" role="alert"><p>Could not retrieve scan progress. {pollError}</p><button onClick={() => setPollError(null)}>Retry status check</button> <button onClick={() => { setJob(null); setPollError(null) }}>Stop following scan</button></div>}
          {error && <div className="error" role="alert"><p>{error}</p>{!showcase && !token && <button onClick={() => { setError(null); setRetry(value => value + 1) }}>Reconnect</button>}</div>}
        </section>
        <FieldGuide/>
      </>}
    </main>
    <footer><div><span className="footer-brand"><Icon name="gate"/>Graveyard</span>
      <span>{showcase ? 'Saved reports from synthetic Git histories' : 'Local analysis · Repository code stays inert'}</span>
      {!showcase && <a href="/api/report-schema" target="_blank" rel="noreferrer">Report schema</a>}
    </div></footer>
  </>
}
