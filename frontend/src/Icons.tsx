import type { Category } from './report'

type IconName = Category | 'gate' | 'terminal' | 'book' | 'arrow' | 'down' | 'branch' | 'folder' | 'file' | 'link'
const paths: Record<IconName, React.ReactNode> = {
  gate: <><path d="M3 21h18M5 20V9l2-4 2 4v11m6 0V9l2-4 2 4v11M9 12q3-6 6 0M9 15q3-5 6 0m-4-2v7m2-7v7M4 9h6m4 0h6"/><path d="M12 2v5m-2-3h4"/></>,
  terminal: <><path d="m4 6 6 6-6 6m9 0h7"/></>,
  book: <><path d="M3 4q5-1 9 2 4-3 9-2v15q-5-1-9 2-4-3-9-2Zm9 2v15"/></>,
  arrow: <path d="M4 12h15m-6-6 6 6-6 6"/>,
  down: <path d="M12 4v15m-6-6 6 6 6-6"/>,
  branch: <><circle cx="6" cy="5" r="2"/><circle cx="18" cy="7" r="2"/><circle cx="6" cy="19" r="2"/><path d="M6 7v10m0-2c9 0 12-2 12-6"/></>,
  folder: <path d="M2 6h8l2 2h10v12H2z"/>,
  file: <path d="M5 2h9l5 5v15H5zM14 2v6h5m-11 5h8m-8 4h6"/>,
  link: <><path d="m9 15 6-6m-5-2 2-2a5 5 0 0 1 7 7l-2 2M7 10l-2 2a5 5 0 0 0 7 7l2-2"/></>,
  tombstones: <><path d="M3 21h18M5 20V10a7 7 0 0 1 14 0v10M8 10a4 4 0 0 1 8 0M9 14h6m-5 3h4"/></>,
  ghosts: <><path d="M4 20V10a8 8 0 0 1 16 0v10l-4-2-4 3-4-3z"/><ellipse cx="9" cy="10" rx=".85" ry="1.5"/><ellipse cx="15" cy="10" rx=".85" ry="1.5"/></>,
  cobwebs: <><path d="M3 3v18M3 3l18 1M3 3l17 16M3 3l7 19M3 3l19 8M3 9q3 0 3-3m-3 8q5-1 5-5 4 0 5-4m-10 14q6-1 7-6 5 0 7-4 3 0 3-5"/></>,
  bus_factor: <><path d="M3 20h18M5 17v-5a4 4 0 0 1 8 0v5m-5-4h2m3 4V8a3 3 0 0 1 6 0v9m-3-7h1"/></>,
}
export default function Icon({ name, size = 18 }: { name: IconName; size?: number }) {
  return <svg aria-hidden="true" focusable="false" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">{paths[name]}</svg>
}
