import EmptyState from '../ui/EmptyState'
import StatusBadge from '../ui/StatusBadge'
import { formatClinicDateTime } from '../../services/scheduleApi'

function initials(name) {
  if (!name) return '–'
  return name
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('')
}

export default function AppointmentTable({
  appointments,
  loading,
  error,
  timezone,
  role,
  loadingDetailsId,
  onSelect,
  onCancel,
  onReschedule,
  onCheckIn,
  onNoShow,
}) {
  const receptionist = role === 'receptionist'
  const showPatient = role !== 'patient'
  const showDoctor = role !== 'doctor'
  const showActions = role === 'patient' || receptionist

  return (
    <>
      {loading && <p className="dash-muted" role="status">Loading appointments…</p>}
      {error && <p className="form-error" role="alert">{error}</p>}
      {!loading && !error && appointments.length === 0 && (
        <EmptyState
          icon="appointments"
          title="No appointments to show"
          message={
            role === 'patient'
              ? 'Book a visit above and it will appear here.'
              : 'Appointments booked against this schedule will appear here.'
          }
        />
      )}
      {!loading && !error && appointments.length > 0 && (
        <div className="table-wrap">
          <table className="appointment-table">
            <thead>
              <tr>
                <th scope="col">Reference</th>
                {showPatient && <th scope="col">Patient</th>}
                {showDoctor && <th scope="col">Doctor</th>}
                <th scope="col">Start</th>
                <th scope="col">Status</th>
                <th scope="col">Details</th>
                {showActions && <th scope="col">Actions</th>}
              </tr>
            </thead>
            <tbody>
              {appointments.map((appointment) => (
                <tr key={appointment.appointmentId}>
                  <td>
                    <span className="appt-ref">#{appointment.appointmentId}</span>
                  </td>
                  {showPatient && (
                    <td>
                      <div className="appt-identity">
                        <span className="appt-avatar" aria-hidden="true">
                          {initials(appointment.patient?.name)}
                        </span>
                        <span className="appt-identity-name">
                          {appointment.patient?.name || 'Unassigned'}
                        </span>
                      </div>
                    </td>
                  )}
                  {showDoctor && (
                    <td>
                      <div className="appt-identity">
                        <span className="appt-avatar" aria-hidden="true">
                          {initials(appointment.doctor.name)}
                        </span>
                        <span className="appt-identity-copy">
                          <strong>{appointment.doctor.name}</strong>
                          <span>{appointment.doctor.specialisation}</span>
                        </span>
                      </div>
                    </td>
                  )}
                  <td>
                    <time className="appt-when" dateTime={appointment.startAt}>
                      {timezone ? formatClinicDateTime(appointment.startAt, timezone) : appointment.startAt}
                    </time>
                  </td>
                  <td>
                    <StatusBadge status={appointment.status} />
                  </td>
                  <td>
                    <button
                      type="button"
                      className="secondary-button"
                      onClick={() => onSelect(appointment.appointmentId)}
                      disabled={loadingDetailsId === appointment.appointmentId}
                    >
                      {loadingDetailsId === appointment.appointmentId ? 'Loading…' : 'View'}
                    </button>
                  </td>
                  {showActions && (
                    <td>
                      {appointment.status === 'BOOKED' ? (
                        <div className="appointment-row-actions">
                          {receptionist && (
                            <button
                              type="button"
                              className="primary-button"
                              onClick={() => onCheckIn(appointment)}
                            >
                              Check in
                            </button>
                          )}
                          {receptionist && (
                            <button
                              type="button"
                              className="danger-button"
                              onClick={() => onNoShow(appointment)}
                              title="Available once the arrival grace period has passed"
                            >
                              No-show
                            </button>
                          )}
                          <button
                            type="button"
                            className="secondary-button"
                            onClick={() => onReschedule(appointment)}
                          >
                            Reschedule
                          </button>
                          <button
                            type="button"
                            className="danger-button"
                            onClick={() => onCancel(appointment)}
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <span className="appt-muted" aria-hidden="true">—</span>
                      )}
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}
