import PasswordInput from '../forms/PasswordInput'
import AvailableSlotPicker from '../schedules/AvailableSlotPicker'
import Card from '../ui/Card'
import InterfaceIcon from '../layout/InterfaceIcon'

export default function WalkInSection({
  patients,
  search,
  onSearchChange,
  onSearch,
  patientsLoading,
  patientsError,
  registration,
  onRegistrationChange,
  registrationError,
  registrationDetails,
  registrationSuccess,
  registrationLoading,
  onRegister,
  selectedPatientId,
  onSelectPatient,
  selectedSlotId,
  onSelectSlot,
  refresh,
  error,
  success,
  loading,
  onWalkIn,
}) {
  return (
    <Card as="details" className="appointment-walk-in">
      <summary className="appointment-walk-in-summary">
        <span className="appointment-walk-in-summary-icon" aria-hidden="true">
          <InterfaceIcon className="interface-icon" name="user-check" />
        </span>
        <span className="appointment-walk-in-summary-copy">
          <strong>Register a walk-in</strong>
          <span>Check in a patient without a prior booking, or register a new one on the spot.</span>
        </span>
        <span className="appointment-walk-in-summary-toggle" aria-hidden="true">
          <InterfaceIcon className="interface-icon" name="arrow-right" />
        </span>
      </summary>
      <div className="appointment-walk-in-body">
        <form className="walk-in-registration" onSubmit={onRegister}>
          <h4>New patient</h4>
          <p className="dash-muted">Create a patient record, then check them in below.</p>
          {registrationError && <p className="form-error" role="alert">{registrationError}</p>}
          {registrationSuccess && <p className="form-success" role="status">{registrationSuccess}</p>}
          <label htmlFor="walk-in-patient-name">Full name</label>
          <input id="walk-in-patient-name" name="name" value={registration.name} onChange={onRegistrationChange} autoComplete="name" />
          {registrationDetails.name && <p className="field-error">{registrationDetails.name}</p>}
          <label htmlFor="walk-in-patient-email">Email</label>
          <input id="walk-in-patient-email" name="email" type="email" value={registration.email} onChange={onRegistrationChange} autoComplete="email" />
          {registrationDetails.email && <p className="field-error">{registrationDetails.email}</p>}
          <label htmlFor="walk-in-patient-password">Temporary password</label>
          <PasswordInput id="walk-in-patient-password" name="password" value={registration.password} onChange={onRegistrationChange} autoComplete="new-password" />
          {registrationDetails.password && <p className="field-error">{registrationDetails.password}</p>}
          <label htmlFor="walk-in-patient-contact">Contact number (optional)</label>
          <input id="walk-in-patient-contact" name="contactNumber" value={registration.contactNumber} onChange={onRegistrationChange} autoComplete="tel" />
          {(registrationDetails.contactNumber || registrationDetails.contact_number) && (
            <p className="field-error">{registrationDetails.contactNumber || registrationDetails.contact_number}</p>
          )}
          <button type="submit" className="secondary-button" disabled={registrationLoading}>
            {registrationLoading ? 'Creating…' : 'Create patient'}
          </button>
        </form>
        <form className="walk-in-check-in" onSubmit={onWalkIn}>
          <h4>Check in walk-in</h4>
          <p className="dash-muted">Search an existing patient and assign a same-day slot. They are checked in immediately.</p>
          {error && <p className="form-error" role="alert">{error}</p>}
          {success && <p className="form-success" role="status">{success}</p>}
          <label htmlFor="walk-in-patient-search">Search patients</label>
          <div className="appointment-patient-search">
            <input
              id="walk-in-patient-search"
              value={search}
              onChange={(event) => onSearchChange(event.target.value)}
            />
            <button type="button" className="secondary-button" onClick={onSearch}>
              Search
            </button>
          </div>
          {patientsLoading && <p className="dash-muted" role="status">Loading patients…</p>}
          {patientsError && <p className="form-error" role="alert">{patientsError}</p>}
          {!patientsLoading && !patientsError && (
            <>
              <label htmlFor="walk-in-patient">Patient</label>
              <select
                id="walk-in-patient"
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
          <AvailableSlotPicker
            value={selectedSlotId}
            onChange={onSelectSlot}
            disabled={loading}
            refreshKey={refresh}
            idPrefix="walk-in-slot"
            sameDayOnly
          />
          <button
            type="submit"
            disabled={loading || !selectedPatientId || !selectedSlotId}
          >
            {loading ? 'Creating walk-in…' : 'Confirm walk-in'}
          </button>
        </form>
      </div>
    </Card>
  )
}
