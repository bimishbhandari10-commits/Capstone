import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../services/api'
import { useAuth } from '../hooks/useAuth'

export default function HomePage() {
  const [backendStatus, setBackendStatus] = useState('checking')
  const { user } = useAuth()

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
    <section className="home-page">
      <h2>SmartCare Clinic</h2>
      <p>Appointment and queue management for patients and clinic staff.</p>
      {!user ? (
        <div className="home-actions">
          <Link className="button-link" to="/login">Log in</Link>
          <Link className="button-link secondary" to="/register">Patient registration</Link>
        </div>
      ) : (
        <Link className="button-link" to={`/${user.role}`}>Open my dashboard</Link>
      )}
      <p role="status" aria-live="polite">
        Backend connection: {backendStatus === 'checking' ? 'Checking…' : backendStatus}
        {backendStatus === 'unavailable' && ' (unable to reach the API)'}
      </p>
    </section>
  )
}
