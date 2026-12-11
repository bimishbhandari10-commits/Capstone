import { formatClinicDateTime } from '../../services/scheduleApi'
import EmptyState from '../ui/EmptyState'
import StatusBadge from '../ui/StatusBadge'

const WEEK_DAYS = [
  'Monday',
  'Tuesday',
  'Wednesday',
  'Thursday',
  'Friday',
  'Saturday',
  'Sunday',
]

function initialOf(name) {
  return (name || '?').trim().charAt(0).toUpperCase()
}

export function AppointmentList({ appointments, emptyMessage, role, timezone }) {
  if (appointments.length === 0) {
    return <EmptyState icon="appointments" title="Nothing scheduled" message={emptyMessage} />
  }

  return (
    <ul className="appt-list">
      {appointments.map((appointment) => {
        const counterpartName = role === 'patient'
          ? appointment.doctor.name
          : appointment.patient?.name || 'Patient details unavailable'
        const counterpartDetail = role === 'patient'
          ? appointment.doctor.specialisation
          : appointment.doctor.name

        return (
          <li className="appt-item" key={appointment.appointmentId}>
            <div className="appt-main">
              <span className="appt-avatar" aria-hidden="true">{initialOf(counterpartName)}</span>
              <div className="appt-copy">
                <strong>{counterpartName}</strong>
                <span>{counterpartDetail}</span>
              </div>
            </div>
            <div className="appt-meta">
              <time dateTime={appointment.startAt}>
                {formatClinicDateTime(appointment.startAt, timezone)}
              </time>
              <StatusBadge status={appointment.status} />
            </div>
          </li>
        )
      })}
    </ul>
  )
}

export function ScheduleSummary({ schedule }) {
  const operatingDays = new Set(schedule.operatingDayNames)

  return (
    <div className="schedule-summary">
      <div className="schedule-days">
        {WEEK_DAYS.map((day) => (
          <span
            className={`schedule-day${operatingDays.has(day) ? ' schedule-day--active' : ''}`}
            key={day}
          >
            {day.slice(0, 3)}
          </span>
        ))}
      </div>
      <div className="schedule-facts">
        <div className="schedule-fact">
          <span>Open hours</span>
          <strong>{schedule.openTime}–{schedule.closeTime}</strong>
        </div>
        <div className="schedule-fact">
          <span>Slot length</span>
          <strong>{schedule.slotDurationMinutes} min</strong>
        </div>
        <div className="schedule-fact">
          <span>Timezone</span>
          <strong>{schedule.timezone}</strong>
        </div>
        <div className="schedule-fact">
          <span>Operating days</span>
          <strong>{schedule.operatingDayNames.length} days</strong>
        </div>
      </div>
    </div>
  )
}
