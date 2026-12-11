import { useEffect, useRef } from 'react'
import { formatClinicDateTime } from '../../services/scheduleApi'

export default function AppointmentCheckInDialog({
  appointment,
  timezone,
  error,
  submitting,
  onClose,
  onConfirm,
}) {
  const dialogRef = useRef(null)
  const closeButtonRef = useRef(null)

  useEffect(() => {
    const dialog = dialogRef.current
    if (dialog && !dialog.open) dialog.showModal()
    closeButtonRef.current?.focus()
  }, [])

  return (
    <dialog
      className="appointment-check-in-dialog"
      ref={dialogRef}
      aria-labelledby="check-in-dialog-title"
      aria-describedby="check-in-dialog-description"
      onClose={onClose}
      onCancel={(event) => {
        if (submitting) event.preventDefault()
      }}
    >
      <form onSubmit={(event) => { event.preventDefault(); onConfirm() }}>
        <h3 id="check-in-dialog-title">Check in appointment</h3>
        <p id="check-in-dialog-description">
          Patient: {appointment.patient?.name || 'Unknown patient'};{' '}
          {appointment.doctor.name} - {appointment.doctor.specialisation};{' '}
          {timezone
            ? formatClinicDateTime(appointment.startAt, timezone)
            : appointment.startAt}
        </p>
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="appointment-check-in-actions">
          <button
            ref={closeButtonRef}
            type="button"
            className="secondary-button"
            onClick={onClose}
            disabled={submitting}
          >
            Cancel
          </button>
          <button
            type="submit"
            className="primary-button"
            disabled={submitting}
          >
            {submitting ? 'Checking in...' : 'Confirm check-in'}
          </button>
        </div>
      </form>
    </dialog>
  )
}
