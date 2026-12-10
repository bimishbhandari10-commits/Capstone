import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../../hooks/useAuth'
import PasswordInput from '../../components/forms/PasswordInput'

const dashboardByRole = {
  patient: '/patient',
  receptionist: '/receptionist',
  doctor: '/doctor',
  administrator: '/administrator',
}

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      const user = await login(email, password)
      const destination = location.state?.from || dashboardByRole[user.role]
      navigate(destination || '/dashboard', { replace: true })
    } catch (requestError) {
      setError(requestError.message || 'Unable to log in.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="auth-page">
      <form className="auth-card" onSubmit={handleSubmit}>
        <h2>Log in</h2>
        {location.state?.registered && (
          <p className="form-success" role="status">Registration complete. You can now log in.</p>
        )}
        {error && <p className="form-error" role="alert">{error}</p>}
        <label htmlFor="email">Email</label>
        <input id="email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" />
        <label htmlFor="password">Password</label>
        <PasswordInput id="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" />
        <button type="submit" disabled={submitting}>{submitting ? 'Logging in...' : 'Log in'}</button>
        <p>New patient? <Link to="/register">Create an account</Link></p>
      </form>
    </section>
  )
}
