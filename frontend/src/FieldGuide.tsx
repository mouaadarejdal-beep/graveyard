import Icon from './Icons'
import { labels, type Category } from './report'

const entries: { category: Category; summary: string; detail: string }[] = [
  { category: 'tombstones', summary: 'Files gone quiet', detail: 'Inspect the last observed commit and the inactivity threshold. Shallow history can limit how far back Graveyard can see.' },
  { category: 'ghosts', summary: 'Planned · Possibly unused code', detail: 'This check would look for symbols without observed references. Dynamic references can make usage difficult to establish.' },
  { category: 'cobwebs', summary: 'Planned · Aging TODOs', detail: 'This check would look for lingering TODO and FIXME comments. A file’s last touch can only approximate the age of a note.' },
  { category: 'bus_factor', summary: 'Planned · Authorship concentration', detail: 'Reports already show historical commit shares. A separate concentration finding depends on an approved threshold.' },
]
export default function FieldGuide() {
  return <section className="guide" id="guide" aria-labelledby="guide-heading">
    <div className="ruled-heading"><Icon name="book"/><h2 id="guide-heading" tabIndex={-1}>Field guide</h2><span className="rule"/></div>
    <div className="guide-entries">{entries.map(entry => <details key={entry.category}>
      <summary><Icon name={entry.category} size={27}/><span><strong>{labels[entry.category]}</strong><small>{entry.summary}</small></span><span className="disclosure" aria-hidden="true">+</span></summary>
      <p>{entry.detail}</p>
    </details>)}</div>
  </section>
}
