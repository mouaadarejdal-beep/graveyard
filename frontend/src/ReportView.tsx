import Icon from './Icons'
import GraveyardMap from './GraveyardMap'
import { useMemo, useRef, useState } from 'react'
import {
  categories, date, descriptions, explain, filterFindings, labels, percent, summarizeCoverage,
  type Category, type Finding, type Report,
} from './report'

function Evidence({ finding }: { finding: Finding }) {
  return <section className="evidence" aria-labelledby="evidence-title">
    <p className="eyebrow">{labels[finding.category]} / Evidence</p>
    <h3 id="evidence-title" tabIndex={-1}>{finding.title}</h3>
    <p className="mono wrap">{finding.path}{finding.line ? `:${finding.line}` : ''}</p>
    {finding.symbol && <p>Symbol: <code>{finding.symbol}</code></p>}
    <dl className="facts">
      <div><dt>Certainty</dt><dd>{explain(finding.certainty)}</dd></div>
      <div><dt>Availability</dt><dd>{explain(finding.status)}</dd></div>
      <div><dt>Method</dt><dd className="mono wrap">{finding.method}</dd></div>
      {Object.entries(finding.evidence).map(([key, value]) => <div key={key}>
        <dt>{explain(key)}</dt>
        <dd className="wrap">{value === null ? 'Unknown' : typeof value === 'object' ?
          <pre>{JSON.stringify(value, null, 2)}</pre> : String(value)}</dd>
      </div>)}
    </dl>
    {finding.limitations.length > 0 && <><h4>Interpret with care</h4><ul className="caveats">
      {finding.limitations.map(note => <li key={note}>{explain(note)}</li>)}
    </ul></>}
  </section>
}

export function ScoreOverview({ report }: { report: Report }) {
  const score = report.score
  return <section className="overview" aria-labelledby="score-title">
    <div className="score-stone">
      <Icon name="gate" size={32}/>
      <h2 id="score-title">Haunting Score</h2>
      <strong className="score-number">{score.value === null ? '—' : score.value.toFixed(1)}</strong>
      <span>{score.value === null ? 'Not available' : 'out of 100'}</span>
      {score.value !== null && <meter min={0} max={100} value={score.value} aria-label="Haunting Score" />}
      <span className="badge">{score.value === null ? 'Score unavailable' : score.provisional ? 'Provisional' : 'Evaluated'}</span>
    </div>
    <div className="overview-copy">
      <p className="eyebrow">Pinned repository snapshot</p>
      <h2>Investigation summary</h2>
      <p>The Haunting Score summarizes maintenance signals across assessed scopes. Interpret it alongside the evidence and coverage for this commit.</p>
      {score.reason && <p className="notice">{explain(score.reason)}</p>}
      <dl className="quick-facts">
        <div><dt>Tracked files</dt><dd>{report.file_evidence.length}</dd></div>
        <div><dt>Findings</dt><dd>{report.findings.length}</dd></div>
        <div><dt>History</dt><dd>{report.repository.history}</dd></div>
        <div><dt>Reference date (UTC)</dt><dd>{date(report.reference_time)}</dd></div>
      </dl>
      {score.components.length > 0 && <details><summary>How this score was calculated</summary>
        <p>Category signals use assessed scopes only. Unavailable checks contribute no weight.</p>
        <div className="table-scroll"><table><thead><tr>
          <th>Category</th><th>Flagged / assessed</th><th>Signal</th><th>Effective weight</th><th>Notes</th>
        </tr></thead><tbody>{score.components.map(component => <tr key={component.category}>
          <th>{labels[component.category]}</th>
          <td>{component.flagged} / {component.assessed}</td>
          <td>{component.signal === null ? 'Unavailable' : component.signal.toFixed(1)}</td>
          <td>{percent(component.effective_weight)}</td><td>{component.reason ? explain(component.reason) : '—'}</td>
        </tr>)}</tbody></table></div>
        <p>Formula {score.formula_version} · Comparability: {score.comparability}</p>
      </details>}
    </div>
  </section>
}

function Coverage({ report }: { report: Report }) {
  const languages = [...new Set(report.coverage.map(check => check.language))].sort()
  const [language, setLanguage] = useState('all')
  const [onlyGaps, setOnlyGaps] = useState(false)
  const checks = report.coverage.filter(check =>
    (language === 'all' || check.language === language) && (!onlyGaps || check.status !== 'completed'))
  return <section className="panel" id="coverage" aria-labelledby="coverage-title">
    <div className="section-heading"><div><p className="eyebrow">Analysis scope</p>
      <h2 id="coverage-title">Coverage & uncertainty</h2></div>
      <span className="badge">{report.status === 'partial' ? 'Partial analysis' : 'Completed analysis'}</span>
    </div>
    <p className="muted">A skipped or unsupported check does not mean a file is free of findings.
      Git evidence applies across languages; source checks have narrower capabilities.</p>
    <div className="toolbar">
      <label>Language <select value={language} onChange={event => setLanguage(event.target.value)}>
        <option value="all">All languages</option>
        {languages.map(item => <option key={item}>{item}</option>)}
      </select></label>
      <label className="checkbox"><input type="checkbox" checked={onlyGaps}
        onChange={event => setOnlyGaps(event.target.checked)} /> Show coverage gaps only</label>
    </div>
    <div className="table-scroll coverage-table" role="region" aria-label="Analysis coverage table" tabIndex={0}><table><caption className="sr-only">Per-file analysis coverage</caption>
      <thead><tr><th>File / language</th><th>Check</th><th>Capability</th><th>Result</th><th>Assessed / eligible</th></tr></thead>
      <tbody>{checks.map((check, index) => <tr key={`${check.path}-${check.category}-${index}`}>
        <td className="path-cell">{check.path}<small>{check.language}</small></td>
        <td>{labels[check.category]}</td><td>{check.capability}</td>
        <td><span>{check.status}</span>{check.reason && <small>{explain(check.reason)}</small>}</td>
        <td>{check.assessed} / {check.eligible}</td>
      </tr>)}</tbody>
    </table>{checks.length === 0 && <p className="empty">No coverage rows match these filters.</p>}</div>
  </section>
}

function Contributors({ report }: { report: Report }) {
  return <details className="panel"><summary>Inspect historical contributor evidence</summary>
    <p className="muted">Counts describe distinct observed commits touching each current path.
      Git identities are not verified people, present-day owners, or staffing information.</p>
    <div className="table-scroll"><table><thead><tr>
      <th>File</th><th>Observed commits</th><th>Known identities</th><th>Highest share</th><th>Distribution</th>
    </tr></thead><tbody>{report.file_evidence.map(file => <tr key={file.path_bytes_base64}>
      <td className="path-cell">{file.path}<small>{file.status}</small></td>
      <td>{file.contributions.total_commits}</td><td>{file.contributions.distinct_contributors}</td>
      <td>{percent(file.contributions.top_share)}</td><td>
        {file.contributions.authors.map(author => <div key={author.id}>
          {author.name}: {author.commits} ({percent(author.share)})
        </div>)}
        {file.contributions.unknown_author_commits > 0 && <small>
          Unknown identities: {file.contributions.unknown_author_commits} commits
        </small>}
      </td>
    </tr>)}</tbody></table></div>
  </details>
}

export default function ReportView({ report, phases = [], snapshotUrl }: {
  report: Report; phases?: string[]; snapshotUrl?: string
}) {
  const [category, setCategory] = useState<Category | 'all'>('all')
  const [query, setQuery] = useState('')
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const matches = useMemo(() => filterFindings(report.findings, category, query), [report, category, query])
  const selected = matches.find(finding => finding.id === selectedId) ?? null
  const trigger = useRef<HTMLElement | null>(null)
  function inspect(finding: Finding, button: HTMLButtonElement, fromMap = false) {
    trigger.current = button
    if (fromMap) { setQuery(''); setCategory('all') }
    setSelectedId(finding.id)
    requestAnimationFrame(() => document.getElementById('evidence-title')?.focus())
  }
  const repository = report.repository
  const caseTitle = repository.fixture
    ? repository.history === 'limited' ? 'Incomplete history' : 'Mixed-language demo'
    : repository.url.replace('https://github.com/', '')
  const assessed = summarizeCoverage(report.coverage, 'tombstones')
  return <div className="report">
    <section className="report-heading">
      <div><p className="eyebrow">{snapshotUrl ? 'Saved demo report' : repository.fixture ? 'Live fixture report' : 'Repository report'}</p>
        <h1>{caseTitle}</h1>
        <p className="mono muted wrap">Pinned commit {repository.commit_id ?? 'unknown'}</p>
      </div>
      <a className="button secondary" href={snapshotUrl ?? `/api/scans/${encodeURIComponent(report.run_id)}/report`} download="graveyard-report.json">
        Download JSON
      </a>
    </section>
    <dl className="report-stats">
      <div><dt>Files in snapshot</dt><dd>{report.file_evidence.length}</dd></div>
      <div><dt>Files dated</dt><dd>{assessed.assessed} <small>of {assessed.eligible}</small></dd></div>
      <div><dt>Findings</dt><dd>{report.findings.length}</dd></div>
      <div><dt>Git history</dt><dd>{repository.history}</dd></div>
    </dl>
    <nav className="section-nav" aria-label="Report sections">
      <a href="#map">Graveyard map</a><a href="#findings">Evidence</a><a href="#coverage">Coverage</a><a href="#score-title">Haunting Score</a>
    </nav>
    <GraveyardMap report={report} onInspect={(finding, button) => inspect(finding, button, true)} />
    <section className="panel" id="findings" aria-labelledby="findings-title">
      <div className="ruled-heading"><Icon name="book" size={22}/><h2 id="findings-title">Evidence register</h2><span className="rule"/></div>
      <nav className="category-grid" aria-label="Filter findings by category">
      {categories.map(item => {
        const coverage = summarizeCoverage(report.coverage, item)
        const count = report.findings.filter(finding => finding.category === item).length
        return <button key={item} className={`category-card ${category === item ? 'selected' : ''}`}
          aria-pressed={category === item} onClick={() => { setCategory(category === item ? 'all' : item); setSelectedId(null) }}>
          <Icon name={item} size={23}/><span className="category-count">{coverage.available ? count : '—'}</span>
          <strong>{labels[item]}</strong>
          <small>{coverage.available ? `${coverage.assessed} / ${coverage.eligible} scopes assessed` : 'Check unavailable'}</small>
        </button>
      })}
    </nav>
    <div className="section-heading"><div>
        <h3>{category === 'all' ? 'All findings' : labels[category]}</h3>
        {category !== 'all' && <p className="muted">{descriptions[category]}</p>}</div>
        <button className="quiet" onClick={() => { setQuery(''); setCategory('all'); setSelectedId(null) }}>Reset filters</button>
      </div>
      <div className="toolbar"><label className="search">Search files or symbols
        <input type="search" value={query} onChange={event => setQuery(event.target.value)} placeholder="e.g. archive/, Main.java, _helper" />
      </label><span className="muted" role="status">{matches.length} matching findings</span></div>
      <div className={`explorer ${selected ? 'with-detail' : ''}`}>
        <div className="table-scroll"><table><caption className="sr-only">Select a finding to inspect its evidence</caption>
          <thead><tr><th>File / finding</th><th>Category</th><th>Evidence state</th></tr></thead>
          <tbody>{matches.map(finding => <tr key={finding.id} className={selected?.id === finding.id ? 'active-row' : ''}>
            <td><button className="finding-link" onClick={event => inspect(finding, event.currentTarget)} aria-expanded={selected?.id === finding.id}>
              {finding.path}{finding.line ? `:${finding.line}` : ''}
            </button><small>{finding.title}{finding.symbol ? ` · ${finding.symbol}` : ''}</small></td>
            <td>{labels[finding.category]}</td><td>{explain(finding.certainty)}<small>{finding.status}</small></td>
          </tr>)}</tbody>
        </table>{matches.length === 0 && <div className="empty"><strong>No findings to show.</strong>
          {category !== 'all' && !summarizeCoverage(report.coverage, category).available &&
            <p>{[...new Set(report.coverage.filter(check => check.category === category && check.reason)
              .map(check => explain(check.reason!)))].join(' ')}</p>}
          <p>Review the <a href="#coverage">coverage and check limitations</a> for this report.</p>
        </div>}</div>
        {selected && <div><button className="quiet close-detail" onClick={() => { setSelectedId(null); trigger.current?.focus() }}>Close evidence ×</button>
          <Evidence finding={selected} /></div>}
      </div>
    </section>
    <Coverage report={report} />
    <ScoreOverview report={report} />
    <Contributors report={report} />
    {phases.length > 0 && <details className="panel"><summary>Observed scan phases</summary>
      <ol className="caveats mono">{phases.map((phase, i) => <li key={i}>{phase}</li>)}</ol>
    </details>}
    <details className="panel"><summary>Run notes & limitations ({report.warnings.length + report.errors.length})</summary>
      <ul className="caveats">{report.warnings.map(note => <li key={note}>{explain(note)}</li>)}</ul>
      {report.errors.map(error => <p role="alert" key={error}>{explain(error)}</p>)}
      <p className="muted">Analyzer {report.analyzer_version} · JSON schema {report.schema_version} ·
        Finished {date(report.completed_at)} UTC</p>
    </details>
  </div>
}
