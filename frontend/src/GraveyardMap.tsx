import { useEffect, useMemo, useRef, useState } from 'react'
import Icon from './Icons'
import { date, explain, labels, type FileEvidence, type Finding, type Report } from './report'

interface PlotFile {
  path: string
  id: string
  evidence?: FileEvidence
  findings: Finding[]
}

export function mapFiles(report: Report): PlotFile[] {
  const files = new Map<string, PlotFile>()
  for (const file of report.file_evidence) {
    files.set(file.path_bytes_base64, { path: file.path, id: file.path_bytes_base64, evidence: file, findings: [] })
  }
  for (const finding of report.findings) {
    const file = files.get(finding.path_bytes_base64) ?? { path: finding.path, id: finding.path_bytes_base64, findings: [] }
    file.findings.push(finding)
    files.set(file.id, file)
  }
  return [...files.values()]
}

export function directoryPlots(files: PlotFile[], directory: string) {
  const folders = new Map<string, { name: string; directory: string; count: number; files: number }>()
  const leaves = []
  for (const file of files) {
    if (!file.path.startsWith(directory)) continue
    const relative = file.path.slice(directory.length)
    const slash = relative.indexOf('/')
    if (slash < 0) {
      leaves.push({ name: relative, file, count: file.findings.length })
    } else {
      const name = relative.slice(0, slash)
      const folder = folders.get(name) ?? { name, directory: directory + name + '/', count: 0, files: 0 }
      folder.files++
      folder.count += file.findings.length
      folders.set(name, folder)
    }
  }
  return [...[...folders.values()].sort((a, b) => a.name.localeCompare(b.name)),
    ...leaves.sort((a, b) => a.name.localeCompare(b.name))]
}

function Monument({ folder, marked }: { folder: boolean; marked: boolean }) {
  return <g className={marked ? 'monument marked' : 'monument'} strokeLinejoin="round" strokeWidth="1.35">
    <path className="plot-ground" d="m-44 5 39-14 48 12L5 19z"/>
    {folder ? <>
      <path d="m-24 0 0-22 25-12 23 9V1L0 12z"/><path d="m-29-21 16-20L0-33l26 7-5 5-21-6-23 11z"/>
      <path className="monument-etch" d="M0-26v36m4-31 16-5M7-16l10-4v17L7 1zm-25 1 8-4v11l-8 4z"/>
    </> : <>
      <path d="M-15 4v-29q0-12 12-16 13-4 16 8l4 2V1L-7 11z"/>
      <path d="M-9 7v-30q0-12 12-15m-7 17 12-4m-12 9 12-4m-11 10 9-3"/>
      <path d="m-19 3 10 6 29-10v5L-9 15l-10-6z"/>
    </>}
  </g>
}

export default function GraveyardMap({ report, onInspect }: {
  report: Report; onInspect: (finding: Finding, trigger: HTMLButtonElement) => void
}) {
  const files = useMemo(() => mapFiles(report), [report])
  const [directory, setDirectory] = useState('')
  const [page, setPage] = useState(0)
  const [selected, setSelected] = useState<PlotFile | null>(null)
  const heading = useRef<HTMLHeadingElement>(null)
  const entries = useMemo(() => directoryPlots(files, directory), [files, directory])
  const canvas = useRef<HTMLDivElement>(null)
  const [columns, setColumns] = useState(4)
  useEffect(() => {
    if (!canvas.current) return
    const observer = new ResizeObserver(([size]) => {
      setColumns(size.contentRect.width < 460 ? 2 : 4)
    })
    observer.observe(canvas.current)
    return () => observer.disconnect()
  }, [])
  const pageSize = 8
  const visible = entries.slice(page * pageSize, (page + 1) * pageSize)
  const ancestors = directory.split('/').filter(Boolean)
  function enter(path: string) {
    setDirectory(path)
    setSelected(null)
    setPage(0)
    heading.current?.focus({ preventScroll: true })
  }
  const checks = selected ? report.coverage.filter(check => check.path === selected.path) : []
  return <section className="map-section" id="map" aria-labelledby="map-title">
    <div className="ruled-heading"><Icon name="gate" size={24}/><h2 id="map-title" ref={heading} tabIndex={-1}>Graveyard map</h2><span className="rule"/></div>
    <p className="muted">Chapels open directories. Headstones reveal file history, and copper marks a reported finding.</p>
    <div className="atlas">
      <div className="atlas-bar"><nav aria-label="Map directory"><Icon name="folder"/><button onClick={() => enter('')}>Root</button>
        {ancestors.map((name, i) => <span key={i}> / <button onClick={() => enter(ancestors.slice(0, i + 1).join('/') + '/')}>{name}</button></span>)}</nav>
        <span className="micro">{entries.length} {entries.length === 1 ? 'entry' : 'entries'}</span>
      </div>
      <div className="atlas-layout"><div className="map-canvas" ref={canvas}>
        {visible.length > 0 ? <svg className="plot-map" viewBox={`0 0 ${columns * 160} ${Math.ceil(visible.length / columns) * 118 + 16}`} aria-label={`Directory plots in ${directory || 'repository root'}`}>
          {visible.map((entry, index) => {
            const folder = 'directory' in entry
            const label = `${folder ? 'Directory' : 'File'} ${entry.name}, ${folder ? entry.files + ' files, ' : ''}${entry.count} findings`
            const activate = () => { if ('directory' in entry) enter(entry.directory); else setSelected(entry.file) }
            return <g className={`map-plot ${!folder && selected?.id === entry.file.id ? 'chosen' : ''}`} key={folder ? entry.directory : entry.file.id}
              role="button" tabIndex={0} aria-label={label} onClick={activate} onKeyDown={event => {
                if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); activate() }
              }} transform={`translate(${80 + index % columns * 160} ${60 + Math.floor(index / columns) * 118})`}>
              <title>{label}</title><rect className="plot-hit" x="-74" y="-48" width="148" height="108" rx="3"/>
              <Monument folder={folder} marked={entry.count > 0}/>
              <text y="36">{entry.name.length > 17 ? entry.name.slice(0, 14) + '…' : entry.name}{folder ? '/' : ''}</text>
              <text y="53" className="plot-count">{entry.count} {entry.count === 1 ? 'finding' : 'findings'}</text>
            </g>
          })}
        </svg> : <p className="empty">This report contains no mapped files.</p>}
        {entries.length > pageSize && <div className="pager"><button disabled={!page} onClick={() => setPage(page - 1)}>Previous</button><span>Page {page + 1} of {Math.ceil(entries.length / pageSize)}</span><button disabled={(page + 1) * pageSize >= entries.length} onClick={() => setPage(page + 1)}>Next</button></div>}
      </div><aside className="plot-inspector" aria-label="Map inspector" aria-live="polite">
        <p className="eyebrow"><Icon name={selected ? 'file' : 'folder'} size={16}/>{selected ? 'File record' : 'Directory record'}</p>
        <h3 className="wrap">{selected?.path ?? (directory || 'Repository root')}</h3>
        {selected ? <>
          {selected.evidence && <dl className="facts"><div><dt>Git evidence</dt><dd>{explain(selected.evidence.status)}</dd></div><div><dt>Last observed (UTC)</dt><dd>{date(selected.evidence.last_observed_at)}</dd></div></dl>}
          {selected.findings.length ? selected.findings.map(finding => <button className="map-finding" key={finding.id} onClick={event => onInspect(finding, event.currentTarget)}><Icon name={finding.category}/><span>Inspect {labels[finding.category]}<small>{finding.title}{finding.line ? ` · L${finding.line}` : ''}</small></span></button>) : <p>No findings reported for this file.</p>}
          {checks.some(check => check.status !== 'completed') && <a href="#coverage">Inspect coverage gaps</a>}
        </> : <p>Select a plot to open its record.</p>}
      </aside></div>
    </div>
  </section>
}
