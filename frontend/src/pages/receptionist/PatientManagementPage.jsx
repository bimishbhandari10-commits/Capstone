import { useEffect, useState } from 'react'
import DoctorDirectory from '../../components/doctors/DoctorDirectory'
import PasswordInput from '../../components/forms/PasswordInput'
import { createPatient, getPatients } from '../../services/directoryApi'

const emptyForm = { name: '', email: '', password: '', contactNumber: '' }

export default function PatientManagementPage() {
  const [search, setSearch] = useState('')
  const [submittedSearch, setSubmittedSearch] = useState('')
  const [page, setPage] = useState(1)
  const [result, setResult] = useState({ items: [], pagination: { page: 1, pages: 0, total: 0 } })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [form, setForm] = useState(emptyForm)
  const [formError, setFormError] = useState('')
  const [details, setDetails] = useState({})
  const [success, setSuccess] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [selectedDoctor, setSelectedDoctor] = useState('')

  useEffect(() => {
    let active = true
    getPatients({ search: submittedSearch, page, limit: 20 })
      .then((data) => {
        if (active) setResult(data)
      })
      .catch((requestError) => {
        if (active) setError(requestError.response?.data?.error?.message || 'Unable to load patients.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [submittedSearch, page])

  function updateField(event) {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }))
  }

  async function handleSearch(event) {
    event.preventDefault()
    setLoading(true)
    setError('')
    setPage(1)
    setSubmittedSearch(search)
  }

  async function handleRegistration(event) {
    event.preventDefault()
    setSubmitting(true)
    setFormError('')
    setDetails({})
    setSuccess('')
    try {
      await createPatient(form)
      setForm(emptyForm)
      setSuccess('Patient account created.')
      setPage(1)
      setSubmittedSearch('')
      setSearch('')
    } catch (requestError) {
      const apiError = requestError.response?.data?.error
      setFormError(apiError?.message || 'Unable to create patient.')
      setDetails(apiError?.details || {})
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="management-page">
      <h2>Patient management</h2>
      <DoctorDirectory value={selectedDoctor} onChange={setSelectedDoctor} />

      <div className="management-grid">
        <form className="patient-registration" onSubmit={handleRegistration}>
          <h3>Register patient</h3>
          {formError && <p className="form-error" role="alert">{formError}</p>}
          {success && <p className="form-success" role="status">{success}</p>}
          <label htmlFor="patient-name">Full name</label>
          <input id="patient-name" name="name" value={form.name} onChange={updateField} autoComplete="name" />
          {details.name && <p className="field-error">{details.name}</p>}
          <label htmlFor="patient-email">Email</label>
          <input id="patient-email" name="email" type="email" value={form.email} onChange={updateField} autoComplete="email" />
          {details.email && <p className="field-error">{details.email}</p>}
          <label htmlFor="patient-password">Temporary password</label>
          <PasswordInput id="patient-password" name="password" value={form.password} onChange={updateField} autoComplete="new-password" />
          {details.password && <p className="field-error">{details.password}</p>}
          <label htmlFor="patient-contact">Contact number (optional)</label>
          <input id="patient-contact" name="contactNumber" value={form.contactNumber} onChange={updateField} autoComplete="tel" />
          {details.contactNumber && <p className="field-error">{details.contactNumber}</p>}
          <button type="submit" disabled={submitting}>{submitting ? 'Creating...' : 'Create patient'}</button>
        </form>

        <div className="patient-results">
          <form className="patient-search" onSubmit={handleSearch}>
            <label htmlFor="patient-search">Search patients</label>
            <div>
              <input id="patient-search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Name, email or contact" />
              <button type="submit">Search</button>
            </div>
          </form>
          {loading && <p role="status">Loading patients...</p>}
          {error && <p className="form-error" role="alert">{error}</p>}
          {!loading && !error && result.items.length === 0 && <p>No patients found.</p>}
          {!loading && result.items.length > 0 && (
            <>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr><th>Name</th><th>Email</th><th>Contact</th><th>Status</th></tr>
                  </thead>
                  <tbody>
                    {result.items.map((patient) => (
                      <tr key={patient.patientId}>
                        <td>{patient.name}</td>
                        <td>{patient.email}</td>
                        <td>{patient.contactNumber || '-'}</td>
                        <td>{patient.active ? 'Active' : 'Inactive'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <nav className="pagination" aria-label="Patient pagination">
                <button type="button" disabled={page <= 1} onClick={() => { setLoading(true); setPage((current) => current - 1) }}>Previous</button>
                <span>Page {result.pagination.page} of {result.pagination.pages}</span>
                <button type="button" disabled={page >= result.pagination.pages} onClick={() => { setLoading(true); setPage((current) => current + 1) }}>Next</button>
              </nav>
            </>
          )}
        </div>
      </div>
    </section>
  )
}
