import { useEffect, useRef, useState } from 'react'
import AppointmentCancellationDialog from '../../components/appointments/AppointmentCancellationDialog'
import AppointmentCheckInDialog from '../../components/appointments/AppointmentCheckInDialog'
import AppointmentNoShowDialog from '../../components/appointments/AppointmentNoShowDialog'
import AppointmentRescheduleDialog from '../../components/appointments/AppointmentRescheduleDialog'
import PasswordInput from '../../components/forms/PasswordInput'
import AvailableSlotPicker from '../../components/schedules/AvailableSlotPicker'
import { createPatient, getPatients } from '../../services/directoryApi'
import {
  cancelAppointment,
  checkInAppointment,
  createAppointment,
  createWalkIn,
  getAppointment,
  getAppointments,
  markAppointmentNoShow,
  rescheduleAppointment,
} from '../../services/appointmentApi'
import {
  formatClinicDateTime,
  getClinicScheduleConfig,
} from '../../services/scheduleApi'

function requestErrorMessage(error) {
  return error.response?.data?.error?.message || error.message || 'Appointment request failed.'
}

function makeIdempotencyKey() {
  if (typeof crypto === 'undefined' || typeof crypto.randomUUID !== 'function') {
    throw new Error('Secure booking retries are not supported by this browser.')
  }
  return crypto.randomUUID()
}

export default function AppointmentManagementPage({ role }) {
  const receptionist = role === 'receptionist'
  const canBook = role === 'patient' || receptionist
  const [appointments, setAppointments] = useState([])
  const [appointmentsLoading, setAppointmentsLoading] = useState(true)
  const [appointmentsError, setAppointmentsError] = useState('')
  const [appointmentsRefreshKey, setAppointmentsRefreshKey] = useState(0)
  const [bookingError, setBookingError] = useState('')
  const [success, setSuccess] = useState('')
  const [selectedSlotId, setSelectedSlotId] = useState('')
  const [selectedPatientId, setSelectedPatientId] = useState('')
  const [slotRefreshKey, setSlotRefreshKey] = useState(0)
  const [submitting, setSubmitting] = useState(false)
  const [timezone, setTimezone] = useState('')
  const [configError, setConfigError] = useState('')
  const [patientSearch, setPatientSearch] = useState('')
  const [submittedPatientSearch, setSubmittedPatientSearch] = useState('')
  const [patientSearchRefreshKey, setPatientSearchRefreshKey] = useState(0)
  const [patients, setPatients] = useState([])
  const [patientsLoading, setPatientsLoading] = useState(false)
  const [patientsError, setPatientsError] = useState('')
  const [selectedDetails, setSelectedDetails] = useState(null)
  const [detailsError, setDetailsError] = useState('')
  const [detailsLoadingId, setDetailsLoadingId] = useState(null)
  const [cancellationTarget, setCancellationTarget] = useState(null)
  const [cancellationError, setCancellationError] = useState('')
  const [cancellationSuccess, setCancellationSuccess] = useState('')
  const [cancellationDialogError, setCancellationDialogError] = useState('')
  const [cancellationSubmitting, setCancellationSubmitting] = useState(false)
  const [rescheduleTarget, setRescheduleTarget] = useState(null)
  const [rescheduleError, setRescheduleError] = useState('')
  const [rescheduleSuccess, setRescheduleSuccess] = useState('')
  const [rescheduleDialogError, setRescheduleDialogError] = useState('')
  const [rescheduleSubmitting, setRescheduleSubmitting] = useState(false)
  const [checkInTarget, setCheckInTarget] = useState(null)
  const [checkInError, setCheckInError] = useState('')
  const [checkInSuccess, setCheckInSuccess] = useState('')
  const [checkInDialogError, setCheckInDialogError] = useState('')
  const [checkInSubmitting, setCheckInSubmitting] = useState(false)
  const [noShowTarget, setNoShowTarget] = useState(null)
  const [noShowError, setNoShowError] = useState('')
  const [noShowSuccess, setNoShowSuccess] = useState('')
  const [noShowDialogError, setNoShowDialogError] = useState('')
  const [noShowSubmitting, setNoShowSubmitting] = useState(false)
  const [walkInPatientId, setWalkInPatientId] = useState('')
  const [walkInSlotId, setWalkInSlotId] = useState('')
  const [walkInLoading, setWalkInLoading] = useState(false)
  const [walkInError, setWalkInError] = useState('')
  const [walkInSuccess, setWalkInSuccess] = useState('')
  const [walkInRegistration, setWalkInRegistration] = useState({
    name: '',
    email: '',
    password: '',
    contactNumber: '',
  })
  const [walkInRegistrationError, setWalkInRegistrationError] = useState('')
  const [walkInRegistrationDetails, setWalkInRegistrationDetails] = useState({})
  const [walkInRegistrationSuccess, setWalkInRegistrationSuccess] = useState('')
  const [walkInRegistrationLoading, setWalkInRegistrationLoading] = useState(false)
  const walkInRequestKey = useRef(null)
  const requestKey = useRef(null)

  useEffect(() => {
    let active = true
    getAppointments({ page: 1, limit: 100 })
      .then((result) => {
        if (active) setAppointments(result.items)
      })
      .catch((error) => {
        if (active) setAppointmentsError(requestErrorMessage(error))
      })
      .finally(() => {
        if (active) setAppointmentsLoading(false)
      })
    return () => {
      active = false
    }
  }, [appointmentsRefreshKey])

  useEffect(() => {
    let active = true
    getClinicScheduleConfig()
      .then((config) => {
        if (active) setTimezone(config.timezone)
      })
      .catch((error) => {
        if (active) setConfigError(requestErrorMessage(error))
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    if (!receptionist) return undefined
    let active = true
    getPatients({ search: submittedPatientSearch, page: 1, limit: 100 })
      .then((result) => {
        if (active) setPatients(result.items)
      })
      .catch((error) => {
        if (active) setPatientsError(requestErrorMessage(error))
      })
      .finally(() => {
        if (active) setPatientsLoading(false)
      })
    return () => {
      active = false
    }
  }, [receptionist, submittedPatientSearch, patientSearchRefreshKey])

  function chooseSlot(slotId) {
    requestKey.current = null
    setSelectedSlotId(slotId)
    setBookingError('')
    setSuccess('')
  }

  function choosePatient(event) {
    requestKey.current = null
    setSelectedPatientId(event.target.value)
    setBookingError('')
    setSuccess('')
  }

  function searchPatients() {
    requestKey.current = null
    setPatientsLoading(true)
    setPatientsError('')
    setSubmittedPatientSearch(patientSearch)
    setPatientSearchRefreshKey((current) => current + 1)
  }

  async function handleBooking(event) {
    event.preventDefault()
    setBookingError('')
    setSuccess('')
    if (!selectedSlotId || (receptionist && !selectedPatientId)) {
      setBookingError(receptionist
        ? 'Select a patient and an available slot.'
        : 'Select an available slot.')
      return
    }

    setSubmitting(true)
    try {
      if (!requestKey.current) requestKey.current = makeIdempotencyKey()
      const payload = { slot_id: Number(selectedSlotId) }
      if (receptionist) payload.patient_id = Number(selectedPatientId)
      const result = await createAppointment(payload, requestKey.current)
      requestKey.current = null
      setSelectedSlotId('')
      setSlotRefreshKey((current) => current + 1)
      setSuccess(result.replayed
        ? 'Your previous booking request was confirmed.'
        : 'Appointment booked successfully.')
      setAppointmentsLoading(true)
      setAppointmentsError('')
      setAppointmentsRefreshKey((current) => current + 1)
    } catch (error) {
      const apiError = error.response?.data?.error
      setBookingError(requestErrorMessage(error))
      if (error.response?.status === 409 && apiError?.code === 'SLOT_UNAVAILABLE') {
        requestKey.current = null
        setSelectedSlotId('')
        setSlotRefreshKey((current) => current + 1)
      }
    } finally {
      setSubmitting(false)
    }
  }

  async function showDetails(appointmentId) {
    setDetailsError('')
    setDetailsLoadingId(appointmentId)
    try {
      setSelectedDetails(await getAppointment(appointmentId))
    } catch (error) {
      setSelectedDetails(null)
      setDetailsError(requestErrorMessage(error))
    } finally {
      setDetailsLoadingId(null)
    }
  }

  function refreshAppointmentsAndSlots() {
    setAppointmentsLoading(true)
    setAppointmentsError('')
    setAppointmentsRefreshKey((current) => current + 1)
    setSlotRefreshKey((current) => current + 1)
    setSelectedSlotId('')
  }

  async function handleCancellation(reason) {
    if (!cancellationTarget) return

    setCancellationSubmitting(true)
    setCancellationDialogError('')
    setCancellationError('')
    setCancellationSuccess('')
    try {
      const cancelledAppointment = await cancelAppointment(
        cancellationTarget.appointmentId,
        cancellationTarget.version,
        reason,
      )
      setCancellationTarget(null)
      setCancellationSuccess('Appointment cancelled. Its time slot is available again.')
      refreshAppointmentsAndSlots()
      if (selectedDetails?.appointmentId === cancelledAppointment.appointmentId) {
        setSelectedDetails(cancelledAppointment)
      }
    } catch (error) {
      const message = requestErrorMessage(error)
      if (error.response?.status === 409) {
        setCancellationTarget(null)
        setCancellationError(message)
        refreshAppointmentsAndSlots()
      } else {
        setCancellationDialogError(message)
      }
    } finally {
      setCancellationSubmitting(false)
    }
  }

  async function handleReschedule(newSlotId) {
    if (!rescheduleTarget) return

    setRescheduleSubmitting(true)
    setRescheduleDialogError('')
    setRescheduleError('')
    setRescheduleSuccess('')
    try {
      const updatedAppointment = await rescheduleAppointment(
        rescheduleTarget.appointmentId,
        newSlotId,
        rescheduleTarget.version,
      )
      setRescheduleTarget(null)
      setRescheduleSuccess('Appointment rescheduled successfully.')
      refreshAppointmentsAndSlots()
      if (selectedDetails?.appointmentId === updatedAppointment.appointmentId) {
        setSelectedDetails(updatedAppointment)
      }
    } catch (error) {
      const message = requestErrorMessage(error)
      if (error.response?.status === 409) {
        setRescheduleTarget(null)
        setRescheduleError(message)
        refreshAppointmentsAndSlots()
      } else {
        setRescheduleDialogError(message)
      }
    } finally {
      setRescheduleSubmitting(false)
    }
  }

  async function handleCheckIn() {
    if (!checkInTarget) return

    setCheckInSubmitting(true)
    setCheckInDialogError('')
    setCheckInError('')
    setCheckInSuccess('')
    try {
      const result = await checkInAppointment(
        checkInTarget.appointmentId,
        checkInTarget.version,
      )
      setCheckInTarget(null)
      setCheckInSuccess(
        result.replayed
          ? `Already checked in. Existing queue token: ${result.queue.tokenNumber}.`
          : `Checked in. Queue token: ${result.queue.tokenNumber}.`,
      )
      refreshAppointmentsAndSlots()
      if (selectedDetails?.appointmentId === result.appointment.appointmentId) {
        setSelectedDetails(result.appointment)
      }
    } catch (error) {
      const message = requestErrorMessage(error)
      if (error.response?.status === 409) {
        setCheckInTarget(null)
        setCheckInError(message)
        refreshAppointmentsAndSlots()
      } else {
        setCheckInDialogError(message)
      }
    } finally {
      setCheckInSubmitting(false)
    }
  }

  async function handleNoShow() {
    if (!noShowTarget) return

    setNoShowSubmitting(true)
    setNoShowDialogError('')
    setNoShowError('')
    setNoShowSuccess('')
    try {
      const updatedAppointment = await markAppointmentNoShow(
        noShowTarget.appointmentId,
        noShowTarget.version,
      )
      setNoShowTarget(null)
      setNoShowSuccess('Appointment marked as no-show.')
      refreshAppointmentsAndSlots()
      if (selectedDetails?.appointmentId === updatedAppointment.appointmentId) {
        setSelectedDetails(updatedAppointment)
      }
    } catch (error) {
      const message = requestErrorMessage(error)
      if (error.response?.status === 409) {
        setNoShowTarget(null)
        setNoShowError(message)
        refreshAppointmentsAndSlots()
      } else {
        setNoShowDialogError(message)
      }
    } finally {
      setNoShowSubmitting(false)
    }
  }

  function updateWalkInRegistration(event) {
    setWalkInRegistration((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }))
  }

  async function handleWalkInRegistration(event) {
    event.preventDefault()
    setWalkInRegistrationError('')
    setWalkInRegistrationDetails({})
    setWalkInRegistrationSuccess('')
    setWalkInRegistrationLoading(true)
    try {
      const patient = await createPatient(walkInRegistration)
      setWalkInRegistration({ name: '', email: '', password: '', contactNumber: '' })
      setWalkInPatientId(String(patient.patientId))
      setPatients((current) => (
        current.some((item) => item.patientId === patient.patientId)
          ? current
          : [patient, ...current]
      ))
      setPatientSearch(patient.email)
      setSubmittedPatientSearch(patient.email)
      setPatientSearchRefreshKey((current) => current + 1)
      setWalkInRegistrationSuccess(`${patient.name} is ready for walk-in check-in.`)
      setWalkInError('')
    } catch (error) {
      const apiError = error.response?.data?.error
      setWalkInRegistrationError(apiError?.message || 'Unable to create patient.')
      setWalkInRegistrationDetails(apiError?.details || {})
    } finally {
      setWalkInRegistrationLoading(false)
    }
  }

  function chooseWalkInPatient(event) {
    walkInRequestKey.current = null
    setWalkInPatientId(event.target.value)
    setWalkInError('')
    setWalkInSuccess('')
  }

  function chooseWalkInSlot(slotId) {
    walkInRequestKey.current = null
    setWalkInSlotId(slotId)
    setWalkInError('')
    setWalkInSuccess('')
  }

  async function handleWalkIn(event) {
    event.preventDefault()
    setWalkInError('')
    setWalkInSuccess('')
    if (!walkInPatientId || !walkInSlotId) {
      setWalkInError('Select a patient and a same-day available slot.')
      return
    }

    setWalkInLoading(true)
    try {
      if (!walkInRequestKey.current) walkInRequestKey.current = makeIdempotencyKey()
      const result = await createWalkIn(
        {
          patient_id: Number(walkInPatientId),
          slot_id: Number(walkInSlotId),
        },
        walkInRequestKey.current,
      )
      walkInRequestKey.current = null
      setWalkInSlotId('')
      setWalkInSuccess(
        result.replayed
          ? `Previous walk-in confirmed. Queue token: ${result.queue.tokenNumber}.`
          : `Walk-in created. Queue token: ${result.queue.tokenNumber}.`,
      )
      setAppointmentsLoading(true)
      setAppointmentsRefreshKey((current) => current + 1)
    } catch (error) {
      const message = requestErrorMessage(error)
      setWalkInError(message)
      if (error.response?.status === 409) {
        walkInRequestKey.current = null
        setWalkInSlotId('')
      }
    } finally {
      setWalkInLoading(false)
    }
  }

  const heading = receptionist
    ? 'Manage appointments'
    : role === 'doctor'
      ? 'My appointments'
      : 'My appointments'

  return (
    <section className="appointments-page">
      <h2>{heading}</h2>
      {canBook && (
        <form className="appointment-booking" onSubmit={handleBooking}>
          <h3>{receptionist ? 'Book for a patient' : 'Book an appointment'}</h3>
          {bookingError && <p className="form-error" role="alert">{bookingError}</p>}
          {success && <p className="form-success" role="status">{success}</p>}
          {configError && <p className="form-error" role="alert">{configError}</p>}
          {receptionist && (
            <>
              <label htmlFor="appointment-patient-search">Search patients</label>
              <div className="appointment-patient-search">
                <input
                  id="appointment-patient-search"
                  value={patientSearch}
                  onChange={(event) => {
                    setPatientSearch(event.target.value)
                    setSelectedPatientId('')
                    requestKey.current = null
                  }}
                />
                <button
                  type="button"
                  className="secondary-button"
                  onClick={searchPatients}
                >
                  Search
                </button>
              </div>
              {patientsLoading && <p role="status">Loading patients...</p>}
              {patientsError && <p className="form-error" role="alert">{patientsError}</p>}
              {!patientsLoading && !patientsError && (
                <>
                  <label htmlFor="appointment-patient">Patient</label>
                  <select
                    id="appointment-patient"
                    value={selectedPatientId}
                    onChange={choosePatient}
                    required
                  >
                    <option value="">Select a patient</option>
                    {patients.map((patient) => (
                      <option key={patient.patientId} value={patient.patientId}>
                        {patient.name} - {patient.email}
                      </option>
                    ))}
                  </select>
                  {patients.length === 0 && <p>No patients found.</p>}
                </>
              )}
            </>
          )}
          <AvailableSlotPicker
            value={selectedSlotId}
            onChange={chooseSlot}
            disabled={submitting}
            refreshKey={slotRefreshKey}
            idPrefix="booking-slot"
          />
          <button type="submit" disabled={submitting || !selectedSlotId || (receptionist && !selectedPatientId)}>
            {submitting ? 'Booking...' : 'Confirm booking'}
          </button>
        </form>
      )}

      {receptionist && (
        <section className="appointment-walk-in" aria-labelledby="walk-in-heading">
          <h3 id="walk-in-heading">Register walk-in</h3>
          <p>Search an existing patient or register one, then assign a same-day future slot. The patient is checked in immediately.</p>
          <form className="walk-in-registration" onSubmit={handleWalkInRegistration}>
            <h4>New patient</h4>
            {walkInRegistrationError && <p className="form-error" role="alert">{walkInRegistrationError}</p>}
            {walkInRegistrationSuccess && <p className="form-success" role="status">{walkInRegistrationSuccess}</p>}
            <label htmlFor="walk-in-patient-name">Full name</label>
            <input id="walk-in-patient-name" name="name" value={walkInRegistration.name} onChange={updateWalkInRegistration} autoComplete="name" />
            {walkInRegistrationDetails.name && <p className="field-error">{walkInRegistrationDetails.name}</p>}
            <label htmlFor="walk-in-patient-email">Email</label>
            <input id="walk-in-patient-email" name="email" type="email" value={walkInRegistration.email} onChange={updateWalkInRegistration} autoComplete="email" />
            {walkInRegistrationDetails.email && <p className="field-error">{walkInRegistrationDetails.email}</p>}
            <label htmlFor="walk-in-patient-password">Temporary password</label>
            <PasswordInput id="walk-in-patient-password" name="password" value={walkInRegistration.password} onChange={updateWalkInRegistration} autoComplete="new-password" />
            {walkInRegistrationDetails.password && <p className="field-error">{walkInRegistrationDetails.password}</p>}
            <label htmlFor="walk-in-patient-contact">Contact number (optional)</label>
            <input id="walk-in-patient-contact" name="contactNumber" value={walkInRegistration.contactNumber} onChange={updateWalkInRegistration} autoComplete="tel" />
            {(walkInRegistrationDetails.contactNumber || walkInRegistrationDetails.contact_number) && (
              <p className="field-error">{walkInRegistrationDetails.contactNumber || walkInRegistrationDetails.contact_number}</p>
            )}
            <button type="submit" className="secondary-button" disabled={walkInRegistrationLoading}>
              {walkInRegistrationLoading ? 'Creating patient...' : 'Create patient'}
            </button>
          </form>
          <form className="walk-in-check-in" onSubmit={handleWalkIn}>
          {walkInError && <p className="form-error" role="alert">{walkInError}</p>}
          {walkInSuccess && <p className="form-success" role="status">{walkInSuccess}</p>}
          <label htmlFor="walk-in-patient-search">Search patients</label>
          <div className="appointment-patient-search">
            <input
              id="walk-in-patient-search"
              value={patientSearch}
              onChange={(event) => {
                setPatientSearch(event.target.value)
                setWalkInPatientId('')
                walkInRequestKey.current = null
              }}
            />
            <button type="button" className="secondary-button" onClick={searchPatients}>
              Search
            </button>
          </div>
          {patientsLoading && <p role="status">Loading patients...</p>}
          {patientsError && <p className="form-error" role="alert">{patientsError}</p>}
          {!patientsLoading && !patientsError && (
            <>
              <label htmlFor="walk-in-patient">Patient</label>
              <select
                id="walk-in-patient"
                value={walkInPatientId}
                onChange={chooseWalkInPatient}
                required
              >
                <option value="">Select a patient</option>
                {patients.map((patient) => (
                  <option key={patient.patientId} value={patient.patientId}>
                    {patient.name} - {patient.email}
                  </option>
                ))}
              </select>
              {patients.length === 0 && <p>No patients found.</p>}
            </>
          )}
          <AvailableSlotPicker
            value={walkInSlotId}
            onChange={chooseWalkInSlot}
            disabled={walkInLoading}
            refreshKey={slotRefreshKey}
            idPrefix="walk-in-slot"
            sameDayOnly
          />
          <button
            type="submit"
            disabled={walkInLoading || !walkInPatientId || !walkInSlotId}
          >
            {walkInLoading ? 'Creating walk-in...' : 'Confirm walk-in'}
          </button>
          </form>
        </section>
      )}

      <section className="appointment-list" aria-labelledby="appointments-heading">
        <h3 id="appointments-heading">Appointments</h3>
        {cancellationSuccess && <p className="form-success" role="status">{cancellationSuccess}</p>}
        {cancellationError && <p className="form-error" role="alert">{cancellationError}</p>}
        {rescheduleSuccess && <p className="form-success" role="status">{rescheduleSuccess}</p>}
        {rescheduleError && <p className="form-error" role="alert">{rescheduleError}</p>}
        {checkInSuccess && <p className="form-success" role="status">{checkInSuccess}</p>}
        {checkInError && <p className="form-error" role="alert">{checkInError}</p>}
        {noShowSuccess && <p className="form-success" role="status">{noShowSuccess}</p>}
        {noShowError && <p className="form-error" role="alert">{noShowError}</p>}
        {appointmentsLoading && <p role="status">Loading appointments...</p>}
        {appointmentsError && <p className="form-error" role="alert">{appointmentsError}</p>}
        {!appointmentsLoading && !appointmentsError && appointments.length === 0 && (
          <p>No appointments found.</p>
        )}
        {!appointmentsLoading && !appointmentsError && appointments.length > 0 && (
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
                        onClick={() => showDetails(appointment.appointmentId)}
                        disabled={detailsLoadingId === appointment.appointmentId}
                      >
                        {detailsLoadingId === appointment.appointmentId ? 'Loading...' : 'View'}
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
                                onClick={() => {
                                  setCheckInDialogError('')
                                  setCheckInError('')
                                  setCheckInTarget(appointment)
                                }}
                              >
                                Check in
                              </button>
                            )}
                            {receptionist && (
                              <button
                                type="button"
                                className="danger-button"
                                onClick={() => {
                                  setNoShowDialogError('')
                                  setNoShowError('')
                                  setNoShowTarget(appointment)
                                }}
                                title="Available once the arrival grace period has passed"
                              >
                                No-show
                              </button>
                            )}
                            <button
                              type="button"
                              className="secondary-button"
                              onClick={() => {
                                setRescheduleDialogError('')
                                setRescheduleError('')
                                setRescheduleTarget(appointment)
                              }}
                            >
                              Reschedule
                            </button>
                            <button
                              type="button"
                              className="danger-button"
                              onClick={() => {
                                setCancellationDialogError('')
                                setCancellationError('')
                                setCancellationTarget(appointment)
                              }}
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
        {detailsError && <p className="form-error" role="alert">{detailsError}</p>}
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
      </section>
      {cancellationTarget && (
        <AppointmentCancellationDialog
          appointment={cancellationTarget}
          timezone={timezone}
          error={cancellationDialogError}
          submitting={cancellationSubmitting}
          onClose={() => setCancellationTarget(null)}
          onConfirm={handleCancellation}
        />
      )}
      {rescheduleTarget && (
        <AppointmentRescheduleDialog
          appointment={rescheduleTarget}
          timezone={timezone}
          error={rescheduleDialogError}
          submitting={rescheduleSubmitting}
          refreshKey={slotRefreshKey}
          onClose={() => setRescheduleTarget(null)}
          onConfirm={handleReschedule}
        />
      )}
      {checkInTarget && (
        <AppointmentCheckInDialog
          appointment={checkInTarget}
          timezone={timezone}
          error={checkInDialogError}
          submitting={checkInSubmitting}
          onClose={() => setCheckInTarget(null)}
          onConfirm={handleCheckIn}
        />
      )}
      {noShowTarget && (
        <AppointmentNoShowDialog
          appointment={noShowTarget}
          timezone={timezone}
          error={noShowDialogError}
          submitting={noShowSubmitting}
          onClose={() => setNoShowTarget(null)}
          onConfirm={handleNoShow}
        />
      )}
    </section>
  )
}
