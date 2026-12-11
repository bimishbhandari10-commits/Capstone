import StatusBadge from '../ui/StatusBadge'
import { formatClinicDateTime } from '../../services/scheduleApi'

export default function AppointmentDetailPanel({ selectedDetails, error, timezone, onClose }) {
  return (
    <>
      {error && <p className="form-error" role="alert">{error}</p>}
      {selectedDetails && (
        <section className="appointment-details" aria-label="Appointment details">
          <div className="appointment-details-head">
            <div className="appointment-details-heading">
              <p className="appointment-details-eyebrow">Reference #{selectedDetails.appointmentId}</p>
              <h4>{selectedDetails.doctor.name}</h4>
            </div>
            <div className="appointment-details-head-actions">
              <StatusBadge status={selectedDetails.status} />
              {onClose && (
                <button type="button" className="secondary-button" onClick={onClose}>
                  Close
                </button>
              )}
            </div>
          </div>
          <dl className="appointment-details-list">
            <div>
              <dt>Doctor</dt>
              <dd>{selectedDetails.doctor.name}</dd>
            </div>
            <div>
              <dt>Specialisation</dt>
              <dd>{selectedDetails.doctor.specialisation}</dd>
            </div>
            {selectedDetails.patient && (
              <div>
                <dt>Patient</dt>
                <dd>{selectedDetails.patient.name}</dd>
              </div>
            )}
            <div>
              <dt>Start</dt>
              <dd>
                {timezone
                  ? formatClinicDateTime(selectedDetails.startAt, timezone)
                  : selectedDetails.startAt}
              </dd>
            </div>
          </dl>
        </section>
      )}
    </>
  )
}
