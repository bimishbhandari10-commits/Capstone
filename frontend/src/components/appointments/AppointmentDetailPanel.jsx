import { formatClinicDateTime } from '../../services/scheduleApi'

export default function AppointmentDetailPanel({ selectedDetails, error, timezone }) {
  return (
    <>
      {error && <p className="form-error" role="alert">{error}</p>}
      {selectedDetails && (
        <section className="appointment-details" aria-label="Appointment details">
          <h4>Appointment {selectedDetails.appointmentId}</h4>
          <p>{selectedDetails.doctor.name} - {selectedDetails.doctor.specialisation}</p>
          {selectedDetails.patient && <p>Patient: {selectedDetails.patient.name}</p>}
          <p>
            {timezone
              ? formatClinicDateTime(selectedDetails.startAt, timezone)
              : selectedDetails.startAt}
          </p>
          <p>Status: {selectedDetails.status.replaceAll('_', ' ')}</p>
        </section>
      )}
    </>
  )
}
