import { formatClinicDateTime } from '../../services/scheduleApi'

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

  return (
    <>
      {loading && <p role="status">Loading appointments...</p>}
      {error && <p className="form-error" role="alert">{error}</p>}
      {!loading && !error && appointments.length === 0 && (
        <p>No appointments found.</p>
      )}
      {!loading && !error && appointments.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Appointment</th>
                {role !== 'patient' && <th>Patient</th>}
                {role !== 'doctor' && <th>Doctor</th>}
                <th>Start</th>
                <th>Status</th>
                <th>Details</th>
                {(role === 'patient' || receptionist) && <th>Actions</th>}
              </tr>
            </thead>
            <tbody>
              {appointments.map((appointment) => (
                <tr key={appointment.appointmentId}>
                  <td>{appointment.appointmentId}</td>
                  {role !== 'patient' && <td>{appointment.patient?.name || '-'}</td>}
                  {role !== 'doctor' && (
                    <td>{appointment.doctor.name} - {appointment.doctor.specialisation}</td>
                  )}
                  <td>{timezone ? formatClinicDateTime(appointment.startAt, timezone) : appointment.startAt}</td>
                  <td>{appointment.status.replaceAll('_', ' ')}</td>
                  <td>
                    <button
                      type="button"
                      className="secondary-button"
                      onClick={() => onSelect(appointment.appointmentId)}
                      disabled={loadingDetailsId === appointment.appointmentId}
                    >
                      {loadingDetailsId === appointment.appointmentId ? 'Loading...' : 'View'}
                    </button>
                  </td>
                  {(role === 'patient' || receptionist) && (
                    <td>
                      {appointment.status === 'BOOKED' && (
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
