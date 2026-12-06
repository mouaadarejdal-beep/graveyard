export const categories = ['tombstones', 'ghosts', 'bus_factor', 'cobwebs'] as const
export type Fixture = 'mixed' | 'limited'
export type Category = typeof categories[number]
export const labels: Record<Category, string> = {
  tombstones: 'Tombstones', ghosts: 'Ghosts', bus_factor: 'Bus-Factor Graves', cobwebs: 'Cobwebs',
}
export const descriptions: Record<Category, string> = {
  tombstones: 'Files with a long silence in their observed Git history.',
  ghosts: 'Supported symbols that may be unused. Investigate before removing.',
  bus_factor: 'Historical contribution concentration, not current team availability.',
  cobwebs: 'Aging TODO and FIXME markers. Last touch is not a creation date.',
}
export interface Finding {
  id: string
  category: Category
  title: string
  path: string
  path_bytes_base64: string
  line: number | null
  symbol: string | null
  certainty: string
  status: string
  method: string
  evidence: Record<string, unknown>
  limitations: string[]
}
export interface Check {
  category: Category
  path: string
  language: string
  capability: 'complete' | 'partial' | 'experimental' | 'unavailable'
  status: 'completed' | 'incomplete' | 'skipped' | 'failed'
  eligible: number
  assessed: number
  flagged: number
  reason: string | null
}
export interface Component {
  category: Category
  eligible: number
  assessed: number
  flagged: number
  signal: number | null
  base_weight: number
  effective_weight: number
  reason: string | null
}
export interface Contributions {
  total_commits: number
  distinct_contributors: number
  unknown_author_commits: number
  top_share: number | null
  top_author_ids: string[]
  authors: { id: string; name: string; commits: number; share: number }[]
}
export interface FileEvidence {
  path: string
  path_bytes_base64: string
  mode: string
  eligible: boolean
  status: string
  evidence_basis: string
  last_observed_commit: string | null
  last_observed_at: string | null
  inactivity_days: number | null
  tombstone: boolean | null
  warnings: string[]
  contributions: Contributions
}
export interface Report {
  schema_version: '1.0'
  analyzer_version: string
  run_id: string
  started_at: string
  completed_at: string
  reference_time: string
  status: 'completed' | 'partial'
  repository: {
    url: string
    commit_id: string | null
    resolved_ref: string | null
    history: 'full' | 'limited' | 'unknown'
    history_scope: string
    fixture: boolean
  }
  settings: Record<string, unknown>
  findings: Finding[]
  coverage: Check[]
  score: {
    value: number | null
    reason: string | null
    formula_version: string
    provisional: boolean
    comparability: 'complete' | 'limited'
    components: Component[]
  }
  warnings: string[]
  errors: string[]
  file_evidence: FileEvidence[]
}
export interface Job {
  id: string
  status: 'queued' | 'running' | 'completed' | 'partial' | 'failed' | 'cancelled'
  phase: string
  error: { code: string; message: string } | null
}
const explanations: Record<string, string> = {
  policy_approval_pending: 'The detector and score policies still need owner approval. These checks have not run.',
  worker_isolation_unverified: 'This local demo ran outside the public GitHub worker.',
  trusted_fixture_only: 'This report analyzes an application-owned synthetic fixture. Nothing was fetched from GitHub.',
  shallow_history: 'Only part of the commit history is present.',
  incomplete_history: 'Observations cover the available history, not the repository’s entire lifetime.',
  no_usable_history: 'There is not enough trustworthy history to determine an age.',
  history_boundary: 'History stops before this file’s earlier changes can be inspected.',
  insufficient_git_evidence: 'There is not enough usable Git evidence to calculate the score.',
  insufficient_categories: 'At least two evaluable categories, including Git evidence, are required.',
  insufficient_commits: 'Too few observed touching commits to evaluate concentration.',
  unsupported: 'This check is unavailable for this language or syntax.',
}
export function explain(code: string): string {
  return explanations[code] ?? code.replaceAll('_', ' ')
}
export function percent(value: number | null): string {
  return value === null ? 'Unknown' : `${(value * 100).toFixed(1)}%`
}
export function date(value: string | null): string {
  if (value === null) return 'Unknown'
  const parsed = new Date(value)
  return Number.isNaN(parsed.getTime()) ? 'Unknown' : parsed.toISOString().slice(0, 10)
}
export function filterFindings(findings: Finding[], category: Category | 'all', query: string): Finding[] {
  const term = query.trim().toLocaleLowerCase()
  return findings.filter(item => (category === 'all' || item.category === category) &&
    `${item.path} ${item.title} ${item.symbol ?? ''}`.toLocaleLowerCase().includes(term))
}
export function summarizeCoverage(checks: Check[], category: Category) {
  const selected = checks.filter(check => check.category === category)
  return {
    files: selected.length,
    assessed: selected.reduce((sum, check) => sum + check.assessed, 0),
    eligible: selected.reduce((sum, check) => sum + check.eligible, 0),
    incomplete: selected.filter(check => check.status !== 'completed').length,
    available: selected.some(check => check.assessed > 0),
  }
}
function record(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}
export function parseReport(value: unknown): Report {
  if (!record(value) || value.schema_version !== '1.0' || !record(value.repository) ||
    !record(value.score) || !Array.isArray(value.findings) || !Array.isArray(value.coverage) ||
    !Array.isArray(value.file_evidence) || !Array.isArray(value.warnings) || !Array.isArray(value.errors) ||
    !['completed', 'partial'].includes(String(value.status))) throw new Error('Unsupported report format.')
  return value as unknown as Report
}
async function request(path: string, init?: RequestInit): Promise<unknown> {
  const response = await fetch(path, init)
  const payload: unknown = await response.json()
  if (!response.ok) {
    const detail = record(payload) ? payload.detail : null
    const message = typeof detail === 'string' ? detail :
      Array.isArray(detail) && record(detail[0]) && typeof detail[0].msg === 'string' ? detail[0].msg :
      record(detail) && typeof detail.message === 'string' ? detail.message : `Request failed (HTTP ${response.status}).`
    throw new Error(message)
  }
  return payload
}
export async function session(signal?: AbortSignal) {
  const value = await request('/api/session', { signal })
  if (!record(value) || typeof value.token !== 'string') throw new Error('Invalid local session.')
  return { token: value.token, publicScanning: value.public_scanning === true }
}
function parseJob(value: unknown): Job {
  if (!record(value) || typeof value.id !== 'string' || !/^[a-f0-9]{32}$/.test(value.id) ||
    !['queued', 'running', 'completed', 'partial', 'failed', 'cancelled'].includes(String(value.status)) ||
    typeof value.phase !== 'string') throw new Error('Invalid scan response.')
  return value as unknown as Job
}
export async function startScan(token: string, url: string, fixture?: Fixture): Promise<Job> {
  return parseJob(await request('/api/scans', {
    method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Graveyard-Token': token },
    body: JSON.stringify({ url, ...(fixture ? { fixture } : {}) }),
  }))
}
export async function pollScan(id: string, signal?: AbortSignal): Promise<Job> {
  return parseJob(await request(`/api/scans/${encodeURIComponent(id)}`, { signal }))
}
export async function loadReport(id: string, signal?: AbortSignal): Promise<Report> {
  return parseReport(await request(`/api/scans/${encodeURIComponent(id)}/report`, { signal }))
}

export function fixtureReportUrl(fixture: Fixture): string {
  return `${import.meta.env.BASE_URL}fixtures/${fixture}.json`
}

export async function loadFixtureReport(fixture: Fixture): Promise<Report> {
  return parseReport(await request(fixtureReportUrl(fixture)))
}
