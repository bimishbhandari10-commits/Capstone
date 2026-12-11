import AvailableSlotPicker from '../schedules/AvailableSlotPicker'
import Card from '../ui/Card'

export default function AppointmentBookingForm({
  receptionist,
  patients,
  search,
  onSearchChange,
  onSearch,
  patientsLoading,
  patientsError,
  bookingError,
  success,
  configError,
  selectedPatientId,
  onSelectPatient,
  selectedSlotId,
  onSelectSlot,
  refresh,
  submitting,
  onBook,
}) {
  return (
    <Card
      as="form"
      className="appointment-booking"
      icon="calendar"
      title={receptionist ? 'Book for a patient' : 'Book an appointment'}
      onSubmit={onBook}
    >
      <p className="appointment-booking-hint">
        Pick a patient and an open slot, then confirm. Slots are shown in the clinic timezone.
      </p>
      {bookingError && <p className="form-error" role="alert">{bookingError}</p>}
      {success && <p className="form-success" role="status">{success}</p>}
      {configError && <p className="form-error" role="alert">{configError}</p>}
      {receptionist && (
        <>
          <label htmlFor="appointment-patient-search">Search patients</label>
          <div className="appointment-patient-search">
            <input
              id="appointment-patient-search"
              value={search}
              onChange={(event) => onSearchChange(event.target.value)}
            />
            <button
              type="button"
              className="secondary-button"
              onClick={onSearch}
            >
              Search
            </button>
          </div>
          {patientsLoading && <p className="dash-muted" role="status">Loading patients…</p>}
          {patientsError && <p className="form-error" role="alert">{patientsError}</p>}
          {!patientsLoading && !patientsError && (
            <>
              <label htmlFor="appointment-patient">Patient</label>
              <select
                id="appointment-patient"
                value={selectedPatientId}
                onChange={(event) => onSelectPatient(event.target.value)}
                required
              >
                <option value="">Select a patient</option>
                {patients.map((patient) => (
                  <option key={patient.patientId} value={patient.patientId}>
                    {patient.name} - {patient.email}
                  </option>
                ))}
              </select>
              {patients.length === 0 && <p className="dash-muted">No patients found.</p>}
            </>
          )}
        </>
      )}
      <AvailableSlotPicker
        value={selectedSlotId}
        onChange={onSelectSlot}
        disabled={submitting}
        refreshKey={refresh}
        idPrefix="booking-slot"
      />
      <div className="appointment-booking-actions">
        <button type="submit" disabled={submitting || !selectedSlotId || (receptionist && !selectedPatientId)}>
          {submitting ? 'Booking…' : 'Confirm booking'}
        </button>
      </div>
    </Card>
  )
}
