import { useAuth } from '../hooks/useAuth'
import { Link } from 'react-router-dom'

const titles = {
  patient: 'Patient dashboard',
  receptionist: 'Receptionist dashboard',
  doctor: 'Doctor dashboard',
  administrator: 'Administrator dashboard',
}

export default function RoleDashboard() {
  const { user } = useAuth()
  return (
    <section className="dashboard">
      <h2>{titles[user.role]}</h2>
      <p>Signed in as {user.name}.</p>
      {user.role === 'receptionist' && (
        <p><Link className="button-link" to="/receptionist/patients">Manage patients</Link></p>
      )}
      {user.role === 'doctor' && (
        <p><Link className="button-link" to="/doctor/schedule">Manage my schedule</Link></p>
      )}
      {user.role === 'administrator' && (
        <p><Link className="button-link" to="/administrator/schedules">Manage schedules</Link></p>
      )}
      <p className="dashboard-note">Appointment and queue features will be available in later phases.</p>
    </section>
  )
}
