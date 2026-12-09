import { useEffect, useState } from 'react'
import api from '../services/api'

export default function HomePage() {
  const [backendStatus, setBackendStatus] = useState('checking')

  useEffect(() => {
    let active = true

    api.get('/health')
      .then(({ data }) => {
        if (active) {
          setBackendStatus(data.status === 'ok' ? 'connected' : 'unavailable')
        }
      })
      .catch(() => {
        if (active) {
          setBackendStatus('unavailable')
        }
      })

    return () => {
      active = false
    }
  }, [])

  return (
    <section>
      <h2>Home</h2>
      <p>Welcome to the clinic appointment and queue management system.</p>
      <p role="status" aria-live="polite">
        Backend connection: {backendStatus === 'checking' ? 'Checking…' : backendStatus}
        {backendStatus === 'unavailable' && ' (unable to reach the API)'}
      </p>
    </section>
  )
}
