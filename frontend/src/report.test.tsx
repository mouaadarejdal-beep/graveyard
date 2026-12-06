import { afterEach, describe, expect, it, vi } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import ReportView, { ScoreOverview } from './ReportView'
import App from './App'
import { directoryPlots, mapFiles } from './GraveyardMap'
import {
  date, explain, filterFindings, loadReport, parseReport, percent, pollScan, session, startScan,
  summarizeCoverage, type Finding, type Report,
} from './report'

afterEach(() => vi.unstubAllGlobals())
const finding: Finding = {
  id: 'file-one', category: 'tombstones', title: 'Inactive file', path: 'archive/old.py',
  path_bytes_base64: 'YXJjaGl2ZS9vbGQucHk=', line: null, symbol: null,
  certainty: 'heuristic', status: 'completed', method: 'git-current-path-nonmerge-v1',
  evidence: { inactivity_days: 366, threshold_days: 365 }, limitations: [],
}
const report: Report = {
  schema_version: '1.0', analyzer_version: '0.2.0', run_id: 'a'.repeat(32),
  started_at: '2026-11-17T00:00:00Z', completed_at: '2026-11-17T00:00:01Z',
  reference_time: '2026-11-17T00:00:00Z', status: 'partial',
  repository: { url: 'https://github.com/graveyard-fixtures/mixed', commit_id: 'a'.repeat(40),
    resolved_ref: 'refs/heads/main', history: 'full', history_scope: 'ancestors', fixture: true },
  settings: {}, findings: [finding], coverage: [
    { category: 'tombstones', path: finding.path, language: 'Python', capability: 'complete',
      status: 'completed', eligible: 1, assessed: 1, flagged: 1, reason: null },
    { category: 'ghosts', path: finding.path, language: 'Python', capability: 'unavailable',
      status: 'skipped', eligible: 1, assessed: 0, flagged: 0, reason: 'policy_approval_pending' },
  ],
  score: { value: null, reason: 'policy_approval_pending', formula_version: 'unconfigured',
    provisional: true, comparability: 'limited', components: [] },
  warnings: ['trusted_fixture_only'], errors: [], file_evidence: [],
}

describe('Evidence presentation', () => {
  it('filters by both category and a case-insensitive path or symbol', () => {
    expect(filterFindings([finding], 'all', 'OLD.PY')).toEqual([finding])
    expect(filterFindings([finding], 'ghosts', '')).toEqual([])
    expect(filterFindings([finding], 'all', 'missing')).toEqual([])
    expect(filterFindings([{ ...finding, symbol: '_helper' }], 'all', 'helper')).toHaveLength(1)
  })
  it('distinguishes unavailable coverage from evaluated zero findings', () => {
    expect(summarizeCoverage(report.coverage, 'ghosts').available).toBe(false)
    expect(summarizeCoverage(report.coverage, 'tombstones').available).toBe(true)
    expect(summarizeCoverage([], 'cobwebs').eligible).toBe(0)
  })
  it('preserves unknown dates and shares', () => {
    expect(percent(null)).toBe('Unknown')
    expect(percent(0.8)).toBe('80.0%')
    expect(date(null)).toBe('Unknown')
    expect(date('invalid')).toBe('Unknown')
    expect(date('2026-11-17T01:00:00+01:00')).toBe('2026-11-17')
    expect(explain('no_usable_history')).toContain('not enough')
  })
  it('never displays a missing score as zero', () => {
    const html = renderToStaticMarkup(<ScoreOverview report={report} />)
    expect(html).toContain('Not available')
    expect(html).toContain('need owner approval')
    expect(html).not.toContain('out of 100')
  })
  it('renders supplied scores and the explanatory contribution table', () => {
    const scored = { ...report, score: { ...report.score, value: 40, reason: null,
      components: [{ category: 'tombstones' as const, eligible: 10, assessed: 10, flagged: 4,
        signal: 40, base_weight: 0.25, effective_weight: 0.5, reason: null }] } }
    const html = renderToStaticMarkup(<ScoreOverview report={scored} />)
    expect(html).toContain('40.0')
    expect(html).toContain('4 / 10')
    expect(html).toContain('50.0%')
  })
  it('renders untrusted repository paths as escaped text', () => {
    const hostile = { ...report, findings: [{ ...finding, path: '<img src=x onerror=alert(1)>' }] }
    const html = renderToStaticMarkup(<ReportView report={hostile} />)
    expect(html).toContain('&lt;img')
    expect(html).not.toContain('<img src=x')
    expect(html).toContain('Download JSON')
    expect(html).toContain('Check unavailable')
  })
  it('provides labeled controls and clearly disclosed fixture operation', () => {
    const html = renderToStaticMarkup(<App />)
    expect(html).toContain('Skip to content')
    expect(html).toContain('for="repository-url"')
    expect(html).toContain('Public scans are disabled')
    expect(html).toContain('Explore mixed-language demo')
  })
  it('rejects unsupported report versions', () => {
    expect(parseReport(report)).toBe(report)
    expect(() => parseReport({ ...report, schema_version: '9.0' })).toThrow('Unsupported')
    expect(() => parseReport(null)).toThrow('Unsupported')
  })
})

describe('Graveyard map', () => {
  it('counts each finding once and preserves the directory hierarchy', () => {
    const other = { ...finding, id: 'other', path: 'archive/deep/file.ts', path_bytes_base64: 'other-path' }
    const nested = mapFiles({ ...report, findings: [finding, { ...finding, id: 'second' }, other] })
    expect(directoryPlots(nested, '')).toEqual([{ name: 'archive', directory: 'archive/', files: 2, count: 3 }])
    const archive = directoryPlots(nested, 'archive/')
    expect(archive[0]).toEqual({ name: 'deep', directory: 'archive/deep/', files: 1, count: 1 })
    expect(archive[1]).toMatchObject({ name: 'old.py', count: 2 })
    expect(directoryPlots(nested, 'archive/deep/')[0]).toMatchObject({ name: 'file.ts', count: 1 })
    expect(directoryPlots(nested, 'arch/')).toEqual([])
  })

  it('retains unflagged files and separates file identities with matching display paths', () => {
    const evidence = {
      path: finding.path, path_bytes_base64: 'separate-path-identity', mode: '100644', eligible: true,
      status: 'incomplete', evidence_basis: 'git', last_observed_commit: null, last_observed_at: null,
      inactivity_days: null, tombstone: null, warnings: ['shallow_history'],
      contributions: { total_commits: 0, distinct_contributors: 0, unknown_author_commits: 0,
        top_share: null, top_author_ids: [], authors: [] },
    }
    const files = mapFiles({ ...report, file_evidence: [evidence, { ...evidence, path_bytes_base64: finding.path_bytes_base64 }] })
    expect(files).toHaveLength(2)
    expect(files[0].findings).toEqual([])
    expect(files[1].findings).toEqual([finding])
  })

  it('renders an explicit empty map when the report has no files or findings', () => {
    const html = renderToStaticMarkup(<ReportView report={{ ...report, findings: [] }} />)
    expect(html).toContain('This report contains no mapped files.')
    expect(html).not.toContain('class="map-plot')
  })
})

describe('Local API client', () => {
  it('obtains a local session without credentials or external requests', async () => {
    const fetcher = vi.fn().mockResolvedValue(Response.json({ token: 'local-token' }))
    vi.stubGlobal('fetch', fetcher)
    expect(await session()).toEqual({ token: 'local-token', publicScanning: false })
    expect(fetcher).toHaveBeenCalledWith('/api/session', { signal: undefined })
  })
  it('sends the fixture selection and session token explicitly', async () => {
    const job = { id: 'b'.repeat(32), status: 'queued', phase: 'Queued', error: null }
    const fetcher = vi.fn().mockResolvedValue(Response.json(job, { status: 202 }))
    vi.stubGlobal('fetch', fetcher)
    expect(await startScan('token', report.repository.url, 'mixed')).toEqual(job)
    const [url, options] = fetcher.mock.calls[0]
    expect(url).toBe('/api/scans')
    expect(options.headers['X-Graveyard-Token']).toBe('token')
    expect(JSON.parse(options.body)).toEqual({ url: report.repository.url, fixture: 'mixed' })
  })
  it('surfaces safe backend failures', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({
      detail: { message: 'Public acquisition is disabled.' },
    }, { status: 503 })))
    await expect(startScan('token', 'https://github.com/a/b')).rejects.toThrow('disabled')
  })
  it('displays the validation feedback from a 422 response', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({
      detail: [{ loc: ['body'], type: 'value_error', msg: 'Provide a GitHub URL.' }],
    }, { status: 422 })))
    await expect(startScan('token', '')).rejects.toThrow('Provide a GitHub URL.')
  })
  it('loads only compatible reports', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json(report)))
    expect(await loadReport(report.run_id)).toEqual(report)
  })
  it('rejects malformed job responses', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({ id: '../escape', status: 'done' })))
    await expect(pollScan('a'.repeat(32))).rejects.toThrow('Invalid scan')
  })
})
