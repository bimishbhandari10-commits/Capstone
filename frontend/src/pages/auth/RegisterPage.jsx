import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../../hooks/useAuth'
import PasswordInput from '../../components/forms/PasswordInput'

export default function RegisterPage() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
    contactNumber: '',
  })
  const [details, setDetails] = useState({})
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  function updateField(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    setDetails({})
    try {
      await register(form)
      navigate('/login', { replace: true, state: { registered: true } })
    } catch (requestError) {
      setError(requestError.message || 'Unable to create account.')
      setDetails(requestError.details || {})
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="auth-page">
      <form className="auth-card" onSubmit={handleSubmit}>
        <h2>Patient registration</h2>
        {error && <p className="form-error" role="alert">{error}</p>}
        <label htmlFor="name">Full name</label>
        <input id="name" name="name" value={form.name} onChange={updateField} autoComplete="name" />
        {details.name && <p className="field-error">{details.name}</p>}
        <label htmlFor="email">Email</label>
        <input id="email" name="email" type="email" value={form.email} onChange={updateField} autoComplete="email" />
        {details.email && <p className="field-error">{details.email}</p>}
        <label htmlFor="password">Password</label>
        <PasswordInput id="password" name="password" value={form.password} onChange={updateField} autoComplete="new-password" />
        {details.password && <p className="field-error">{details.password}</p>}
        <label htmlFor="contactNumber">Contact number (optional)</label>
        <input id="contactNumber" name="contactNumber" value={form.contactNumber} onChange={updateField} autoComplete="tel" />
        {details.contactNumber && <p className="field-error">{details.contactNumber}</p>}
        <button type="submit" disabled={submitting}>{submitting ? 'Creating account...' : 'Register'}</button>
        <p>Already registered? <Link to="/login">Log in</Link></p>
      </form>
    </section>
  )
}
