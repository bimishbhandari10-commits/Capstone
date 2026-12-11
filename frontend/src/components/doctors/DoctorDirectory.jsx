import { useEffect, useState } from 'react'
import { getDoctors } from '../../services/directoryApi'

export default function DoctorDirectory({
  value,
  onChange,
  label = 'Doctor',
  id = 'doctor-directory',
}) {
  const [doctors, setDoctors] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    getDoctors()
      .then((items) => {
        if (active) setDoctors(items)
      })
      .catch((requestError) => {
        if (active) {
          setError(requestError.response?.data?.error?.message || 'Unable to load doctors.')
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  return (
    <div className="directory-select">
      <label htmlFor={id}>{label}</label>
      {loading && <p role="status">Loading doctors...</p>}
      {error && <p className="form-error" role="alert">{error}</p>}
      <select
        id={id}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        disabled={loading}
      >
        <option value="">Select a doctor</option>
        {doctors.map((doctor) => (
          <option key={doctor.doctorId} value={doctor.doctorId}>
            {doctor.name} - {doctor.specialisation}
          </option>
        ))}
      </select>
    </div>
  )
}
