import { formatClinicDateTime } from '../../services/scheduleApi'
import InterfaceIcon from '../layout/InterfaceIcon'

export function DashboardStatCard({ label, value, detail, icon }) {
  return (
    <article className="dashboard-stat-card">
      <div className="dashboard-stat-heading">
        <h3>{label}</h3>
        <span className="dashboard-icon-badge">
          <InterfaceIcon className="interface-icon" name={icon} />
        </span>
      </div>
      <p className="dashboard-stat-value">{value}</p>
      <p className="dashboard-stat-detail">{detail}</p>
    </article>
  )
}

export function DashboardPanel({ title, icon, children }) {
  return (
    <section className="dashboard-panel" aria-label={title}>
      <div className="dashboard-panel-heading">
        <InterfaceIcon className="interface-icon" name={icon} />
        <h3>{title}</h3>
      </div>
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
            <div className="dashboard-appointment-person">
              <span className="dashboard-appointment-icon">
                <InterfaceIcon className="interface-icon" name="appointments" />
              </span>
              <div>
                <p className="dashboard-appointment-name">{counterpartName}</p>
                <p className="dashboard-appointment-detail">{counterpartDetail}</p>
              </div>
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
