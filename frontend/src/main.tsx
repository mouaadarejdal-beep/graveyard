import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { checkBackend } from './health'
import './style.css'

function App() {
  const [connection, setConnection] = useState('Checking backend…')
  useEffect(() => {
    const controller = new AbortController()
    checkBackend(controller.signal)
      .then(() => setConnection('Backend connected'))
      .catch(() => {
        if (!controller.signal.aborted) setConnection('Backend unavailable — start make dev-api')
      })
    return () => controller.abort()
  }, [])

  return (
    <main>
      <p className="eyebrow">Local repository investigation</p>
      <h1>Graveyard</h1>
      <p className="intro">A place to uncover the maintenance stories buried in your code.</p>
      <section aria-labelledby="setup-title">
        <h2 id="setup-title">Development environment</h2>
        <p role="status">{connection}</p>
        <p>The application foundation is ready. Repository scanning is not implemented yet.</p>
      </section>
      <p className="footnote">Planned: Tombstones · Ghosts · Bus-Factor Graves · Cobwebs</p>
    </main>
  )
}

createRoot(document.getElementById('root')!).render(<StrictMode><App /></StrictMode>)
