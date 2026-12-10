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
      <p className="dashboard-note">This portal is ready for F02. Feature operations will be enabled in later phases.</p>
    </section>
  )
}
