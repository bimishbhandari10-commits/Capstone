import { useState } from 'react'
import AppointmentBookingForm from '../../components/appointments/AppointmentBookingForm'
import AppointmentCancellationDialog from '../../components/appointments/AppointmentCancellationDialog'
import AppointmentCheckInDialog from '../../components/appointments/AppointmentCheckInDialog'
import AppointmentDetailPanel from '../../components/appointments/AppointmentDetailPanel'
import AppointmentNoShowDialog from '../../components/appointments/AppointmentNoShowDialog'
import AppointmentRescheduleDialog from '../../components/appointments/AppointmentRescheduleDialog'
import AppointmentTable from '../../components/appointments/AppointmentTable'
import WalkInSection from '../../components/appointments/WalkInSection'
import { useAppointments } from '../../hooks/useAppointments'
import { useAppointmentDetails } from '../../hooks/useAppointmentDetails'
import { useBooking } from '../../hooks/useBooking'
import { useClinicConfig } from '../../hooks/useClinicConfig'
import { usePatients } from '../../hooks/usePatients'
import { useWalkIn } from '../../hooks/useWalkIn'
import {
  cancelAppointment,
  checkInAppointment,
  markAppointmentNoShow,
  rescheduleAppointment,
} from '../../services/appointmentApi'
import { requestErrorMessage } from '../../utils/appointmentHelpers'

export default function AppointmentManagementPage({ role }) {
  const receptionist = role === 'receptionist'
  const canBook = role === 'patient' || receptionist

  const { appointments, loading: appointmentsLoading, error: appointmentsError, refresh: refreshAppointments } = useAppointments()
  const { timezone, error: configError } = useClinicConfig()
  const patientsState = usePatients(receptionist)
  const booking = useBooking({ receptionist, onBooked: refreshAppointments })
  const walkIn = useWalkIn({
    patientsState,
    onWalkInCreated: () => refreshAppointments(false),
  })
  const details = useAppointmentDetails()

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

  function refreshAppointmentsAndSlots() {
    refreshAppointments()
    booking.refreshSlots()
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
      details.updateIfSelected(cancelledAppointment)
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
      details.updateIfSelected(updatedAppointment)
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
      details.updateIfSelected(result.appointment)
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
      details.updateIfSelected(updatedAppointment)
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

  function openCancellation(appointment) {
    setCancellationDialogError('')
    setCancellationError('')
    setCancellationTarget(appointment)
  }

  function openReschedule(appointment) {
    setRescheduleDialogError('')
    setRescheduleError('')
    setRescheduleTarget(appointment)
  }

  function openCheckIn(appointment) {
    setCheckInDialogError('')
    setCheckInError('')
    setCheckInTarget(appointment)
  }

  function openNoShow(appointment) {
    setNoShowDialogError('')
    setNoShowError('')
    setNoShowTarget(appointment)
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
        <AppointmentBookingForm
          receptionist={receptionist}
          patients={patientsState.patients}
          search={patientsState.search}
          onSearchChange={(value) => {
            patientsState.setSearch(value)
            booking.clearPatientSelection()
          }}
          onSearch={patientsState.searchPatients}
          patientsLoading={patientsState.loading}
          patientsError={patientsState.error}
          bookingError={booking.bookingError}
          success={booking.success}
          configError={configError}
          selectedPatientId={booking.selectedPatientId}
          onSelectPatient={booking.choosePatient}
          selectedSlotId={booking.selectedSlotId}
          onSelectSlot={booking.chooseSlot}
          refresh={booking.slotRefreshKey}
          submitting={booking.submitting}
          onBook={booking.handleBooking}
        />
      )}

      {receptionist && (
        <WalkInSection
          patients={patientsState.patients}
          search={patientsState.search}
          onSearchChange={(value) => {
            patientsState.setSearch(value)
            walkIn.clearPatientSelection()
          }}
          onSearch={patientsState.searchPatients}
          patientsLoading={patientsState.loading}
          patientsError={patientsState.error}
          registration={walkIn.walkInRegistration}
          onRegistrationChange={walkIn.updateRegistration}
          registrationError={walkIn.walkInRegistrationError}
          registrationDetails={walkIn.walkInRegistrationDetails}
          registrationSuccess={walkIn.walkInRegistrationSuccess}
          registrationLoading={walkIn.walkInRegistrationLoading}
          onRegister={walkIn.handleWalkInRegistration}
          selectedPatientId={walkIn.walkInPatientId}
          onSelectPatient={walkIn.chooseWalkInPatient}
          selectedSlotId={walkIn.walkInSlotId}
          onSelectSlot={walkIn.chooseWalkInSlot}
          refresh={booking.slotRefreshKey}
          error={walkIn.walkInError}
          success={walkIn.walkInSuccess}
          loading={walkIn.walkInLoading}
          onWalkIn={walkIn.handleWalkIn}
        />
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
        <AppointmentTable
          appointments={appointments}
          loading={appointmentsLoading}
          error={appointmentsError}
          timezone={timezone}
          role={role}
          loadingDetailsId={details.loadingId}
          onSelect={details.showDetails}
          onCancel={openCancellation}
          onReschedule={openReschedule}
          onCheckIn={openCheckIn}
          onNoShow={openNoShow}
        />
        <AppointmentDetailPanel
          selectedDetails={details.selectedDetails}
          error={details.error}
          timezone={timezone}
        />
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
          refreshKey={booking.slotRefreshKey}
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
