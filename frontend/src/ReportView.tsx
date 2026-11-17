import { useMemo, useState } from 'react'
import {
  categories, date, descriptions, explain, filterFindings, labels, percent, summarizeCoverage,
  type Category, type Finding, type Report,
} from './report'

function Evidence({ finding }: { finding: Finding }) {
  return <section className="evidence" aria-labelledby="evidence-title">
    <p className="eyebrow">Evidence, not a verdict</p>
    <h3 id="evidence-title">{finding.title}</h3>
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
      <span aria-hidden="true" className="stone-mark">✦</span>
      <h2 id="score-title">Haunting Score</h2>
      <strong className="score-number">{score.value === null ? '—' : score.value.toFixed(1)}</strong>
      <span>{score.value === null ? 'Not available' : 'out of 100'}</span>
      {score.value !== null && <meter min={0} max={100} value={score.value} aria-label="Haunting Score" />}
      <span className="badge">{score.value === null ? 'Score unavailable' : score.provisional ? 'Provisional' : 'Evaluated'}</span>
    </div>
    <div className="overview-copy">
      <p className="eyebrow">Read the story behind the number</p>
      <h2>Every finding needs context.</h2>
      <p>A maintenance investigation signal. It is not a quality grade, a security score,
        or a recommendation to delete code.</p>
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
          <th>Category</th><th>Flagged / assessed</th><th>Signal</th><th>Effective weight</th>
        </tr></thead><tbody>{score.components.map(component => <tr key={component.category}>
          <th>{labels[component.category]}</th>
          <td>{component.flagged} / {component.assessed}</td>
          <td>{component.signal === null ? 'Unavailable' : component.signal.toFixed(1)}</td>
          <td>{percent(component.effective_weight)}</td>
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
  return <section className="panel" aria-labelledby="coverage-title">
    <div className="section-heading"><div><p className="eyebrow">What we could see</p>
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
    <div className="table-scroll coverage-table"><table><caption className="sr-only">Per-file analysis coverage</caption>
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

export default function ReportView({ report }: { report: Report }) {
  const [category, setCategory] = useState<Category | 'all'>('all')
  const [query, setQuery] = useState('')
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const matches = useMemo(() => filterFindings(report.findings, category, query), [report, category, query])
  const selected = matches.find(finding => finding.id === selectedId) ?? null
  return <div className="report">
    <section className="report-heading">
      <div><p className="eyebrow">{report.repository.fixture ? 'Synthetic fixture report' : 'Repository report'}</p>
        <h2>{report.repository.url.replace('https://github.com/', '')}</h2>
        <p className="mono muted wrap">Pinned commit: {report.repository.commit_id ?? 'Empty history'}</p>
      </div>
      <a className="button secondary" href={`/api/scans/${encodeURIComponent(report.run_id)}/report`} download>
        Download JSON <span aria-hidden="true">↓</span>
      </a>
    </section>
    <ScoreOverview report={report} />
    <nav className="category-grid" aria-label="Filter findings by category">
      {categories.map((item, index) => {
        const coverage = summarizeCoverage(report.coverage, item)
        const count = report.findings.filter(finding => finding.category === item).length
        return <button key={item} className={`category-card ${category === item ? 'selected' : ''}`}
          aria-pressed={category === item} onClick={() => { setCategory(category === item ? 'all' : item); setSelectedId(null) }}>
          <span className="category-index">0{index + 1}</span><span className="category-count">{coverage.available ? count : '—'}</span>
          <strong>{labels[item]}</strong><span>{descriptions[item]}</span>
          <small>{coverage.available ? `${coverage.assessed} / ${coverage.eligible} scopes assessed` : 'Check unavailable'}</small>
        </button>
      })}
    </nav>
    <section className="panel" aria-labelledby="findings-title">
      <div className="section-heading"><div><p className="eyebrow">The evidence explorer</p>
        <h2 id="findings-title">{category === 'all' ? 'All findings' : labels[category]}</h2></div>
        <button className="quiet" onClick={() => { setQuery(''); setCategory('all'); setSelectedId(null) }}>Reset filters</button>
      </div>
      <div className="toolbar"><label className="search">Search files or symbols
        <input type="search" value={query} onChange={event => setQuery(event.target.value)} placeholder="e.g. archive/, Main.java, _helper" />
      </label><span className="muted" role="status">{matches.length} matching findings</span></div>
      <div className={`explorer ${selected ? 'with-detail' : ''}`}>
        <div className="table-scroll"><table><caption className="sr-only">Select a finding to inspect its evidence</caption>
          <thead><tr><th>File / finding</th><th>Category</th><th>Evidence state</th></tr></thead>
          <tbody>{matches.map(finding => <tr key={finding.id} className={selected?.id === finding.id ? 'active-row' : ''}>
            <td><button className="finding-link" onClick={() => setSelectedId(finding.id)} aria-expanded={selected?.id === finding.id}>
              {finding.path}{finding.line ? `:${finding.line}` : ''}
            </button><small>{finding.title}{finding.symbol ? ` · ${finding.symbol}` : ''}</small></td>
            <td>{labels[finding.category]}</td><td>{explain(finding.certainty)}<small>{finding.status}</small></td>
          </tr>)}</tbody>
        </table>{matches.length === 0 && <div className="empty"><strong>No findings to show.</strong>
          <p>Try another filter, then check coverage below. Unavailable checks are not a clean bill of health.</p>
        </div>}</div>
        {selected && <div><button className="quiet close-detail" onClick={() => setSelectedId(null)}>Close evidence ×</button>
          <Evidence finding={selected} /></div>}
      </div>
    </section>
    <Coverage report={report} />
    <Contributors report={report} />
    <details className="panel"><summary>Run notes & limitations ({report.warnings.length + report.errors.length})</summary>
      <ul className="caveats">{report.warnings.map(note => <li key={note}>{explain(note)}</li>)}</ul>
      {report.errors.map(error => <p role="alert" key={error}>{explain(error)}</p>)}
      <p className="muted">Analyzer {report.analyzer_version} · JSON schema {report.schema_version} ·
        Finished {date(report.completed_at)} UTC</p>
    </details>
  </div>
}
