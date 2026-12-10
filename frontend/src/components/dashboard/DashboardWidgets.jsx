import { formatClinicDateTime } from '../../services/scheduleApi'

export function DashboardStatCard({ label, value, detail }) {
  return (
    <article className="dashboard-stat-card">
      <h3>{label}</h3>
      <p className="dashboard-stat-value">{value}</p>
      <p className="dashboard-stat-detail">{detail}</p>
    </article>
  )
}

export function DashboardPanel({ title, children }) {
  return (
    <section className="dashboard-panel" aria-label={title}>
      <h3>{title}</h3>
      {children}
    </section>
  )
}

export function AppointmentList({ appointments, emptyMessage, role, timezone }) {
  if (appointments.length === 0) {
    return <p className="dashboard-empty">{emptyMessage}</p>
  }

  return (
    <ul className="dashboard-appointment-list">
      {appointments.map((appointment) => {
        const counterpartName = role === 'patient'
          ? appointment.doctor.name
          : appointment.patient?.name || 'Patient details unavailable'
        const counterpartDetail = role === 'patient'
          ? appointment.doctor.specialisation
          : appointment.doctor.name

        return (
          <li className="dashboard-appointment-item" key={appointment.appointmentId}>
            <div>
              <p className="dashboard-appointment-name">{counterpartName}</p>
              <p className="dashboard-appointment-detail">{counterpartDetail}</p>
            </div>
            <div className="dashboard-appointment-time">
              <time dateTime={appointment.startAt}>
                {formatClinicDateTime(appointment.startAt, timezone)}
              </time>
              <span>{appointment.status.replaceAll('_', ' ')}</span>
            </div>
          </li>
        )
      })}
    </ul>
  )
}
