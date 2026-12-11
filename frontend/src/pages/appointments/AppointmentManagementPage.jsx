import { useState } from 'react'
import AppointmentBookingForm from '../../components/appointments/AppointmentBookingForm'
import AppointmentCancellationDialog from '../../components/appointments/AppointmentCancellationDialog'
import AppointmentCheckInDialog from '../../components/appointments/AppointmentCheckInDialog'
import AppointmentDetailPanel from '../../components/appointments/AppointmentDetailPanel'
import AppointmentNoShowDialog from '../../components/appointments/AppointmentNoShowDialog'
import AppointmentRescheduleDialog from '../../components/appointments/AppointmentRescheduleDialog'
import AppointmentTable from '../../components/appointments/AppointmentTable'
import WalkInSection from '../../components/appointments/WalkInSection'
import Card from '../../components/ui/Card'
import PageHeader from '../../components/ui/PageHeader'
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

const ROLE_CONTENT = {
  receptionist: {
    eyebrow: 'SmartCare · Reception',
    title: 'Appointments',
    description: 'Book visits on behalf of patients, check them in, and manage cancellations or no-shows.',
  },
  doctor: {
    eyebrow: 'SmartCare · Doctor',
    title: 'My appointments',
    description: 'Every appointment booked against your schedule.',
  },
  patient: {
    eyebrow: 'SmartCare · Patient',
    title: 'My appointments',
    description: 'Book a new visit and manage the appointments you already hold.',
  },
}

export default function AppointmentManagementPage({ role }) {
  const receptionist = role === 'receptionist'
  const canBook = role === 'patient' || receptionist
  const content = ROLE_CONTENT[role] || ROLE_CONTENT.patient

  const { appointments, loading: appointmentsLoading, error: appointmentsError, refresh: refreshAppointments } = useAppointments()
  const { timezone, error: configError } = useClinicConfig()
  const patientsState = usePatients(receptionist)
  const booking = useBooking({ receptionist, onBooked: refreshAppointments })
  const walkIn = useWalkIn({
    patientsState,
    onWalkInCreated: () => refreshAppointments(false),
  })
  const details = useAppointmentDetails()

  const [notice, setNotice] = useState(null)
  const [cancellationTarget, setCancellationTarget] = useState(null)
  const [cancellationDialogError, setCancellationDialogError] = useState('')
  const [cancellationSubmitting, setCancellationSubmitting] = useState(false)
  const [rescheduleTarget, setRescheduleTarget] = useState(null)
  const [rescheduleDialogError, setRescheduleDialogError] = useState('')
  const [rescheduleSubmitting, setRescheduleSubmitting] = useState(false)
  const [checkInTarget, setCheckInTarget] = useState(null)
  const [checkInDialogError, setCheckInDialogError] = useState('')
  const [checkInSubmitting, setCheckInSubmitting] = useState(false)
  const [noShowTarget, setNoShowTarget] = useState(null)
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
    setNotice(null)
    try {
      const cancelledAppointment = await cancelAppointment(
        cancellationTarget.appointmentId,
        cancellationTarget.version,
        reason,
      )
      setCancellationTarget(null)
      setNotice({ tone: 'success', message: 'Appointment cancelled. Its time slot is available again.' })
      refreshAppointmentsAndSlots()
      details.updateIfSelected(cancelledAppointment)
    } catch (error) {
      const message = requestErrorMessage(error)
      if (error.response?.status === 409) {
        setCancellationTarget(null)
        setNotice({ tone: 'error', message })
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
    setNotice(null)
    try {
      const updatedAppointment = await rescheduleAppointment(
        rescheduleTarget.appointmentId,
        newSlotId,
        rescheduleTarget.version,
      )
      setRescheduleTarget(null)
      setNotice({ tone: 'success', message: 'Appointment rescheduled successfully.' })
      refreshAppointmentsAndSlots()
      details.updateIfSelected(updatedAppointment)
    } catch (error) {
      const message = requestErrorMessage(error)
      if (error.response?.status === 409) {
        setRescheduleTarget(null)
        setNotice({ tone: 'error', message })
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
    setNotice(null)
    try {
      const result = await checkInAppointment(
        checkInTarget.appointmentId,
        checkInTarget.version,
      )
      setCheckInTarget(null)
      setNotice({
        tone: 'success',
        message: result.replayed
          ? `Already checked in. Existing queue token: ${result.queue.tokenNumber}.`
          : `Checked in. Queue token: ${result.queue.tokenNumber}.`,
      })
      refreshAppointmentsAndSlots()
      details.updateIfSelected(result.appointment)
    } catch (error) {
      const message = requestErrorMessage(error)
      if (error.response?.status === 409) {
        setCheckInTarget(null)
        setNotice({ tone: 'error', message })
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
    setNotice(null)
    try {
      const updatedAppointment = await markAppointmentNoShow(
        noShowTarget.appointmentId,
        noShowTarget.version,
      )
      setNoShowTarget(null)
      setNotice({ tone: 'success', message: 'Appointment marked as no-show.' })
      refreshAppointmentsAndSlots()
      details.updateIfSelected(updatedAppointment)
    } catch (error) {
      const message = requestErrorMessage(error)
      if (error.response?.status === 409) {
        setNoShowTarget(null)
        setNotice({ tone: 'error', message })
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
    setNotice(null)
    setCancellationTarget(appointment)
  }

  function openReschedule(appointment) {
    setRescheduleDialogError('')
    setNotice(null)
    setRescheduleTarget(appointment)
  }

  function openCheckIn(appointment) {
    setCheckInDialogError('')
    setNotice(null)
    setCheckInTarget(appointment)
  }

  function openNoShow(appointment) {
    setNoShowDialogError('')
    setNotice(null)
    setNoShowTarget(appointment)
  }

  return (
    <section className="appointments-page">
      <PageHeader
        eyebrow={content.eyebrow}
        title={content.title}
        description={content.description}
      />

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

      <Card
        className="appointment-list"
        icon="appointments"
        title="Appointments"
        aria-label="Appointments"
        action={
          !appointmentsLoading && !appointmentsError ? (
            <span className="ui-card-count">
              {appointments.length} {appointments.length === 1 ? 'appointment' : 'appointments'}
            </span>
          ) : null
        }
      >
        {notice && (
          <p
            className={notice.tone === 'error' ? 'form-error' : 'form-success'}
            role={notice.tone === 'error' ? 'alert' : 'status'}
          >
            {notice.message}
          </p>
        )}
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
          onClose={details.dismiss}
        />
      </Card>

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
