import { useEffect, useRef } from 'react'
import { formatClinicDateTime } from '../../services/scheduleApi'

export default function AppointmentNoShowDialog({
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
      className="appointment-cancellation-dialog"
      ref={dialogRef}
      aria-labelledby="no-show-dialog-title"
      aria-describedby="no-show-dialog-description"
      onClose={onClose}
      onCancel={(event) => {
        if (submitting) event.preventDefault()
      }}
    >
      <form onSubmit={(event) => { event.preventDefault(); onConfirm() }}>
        <h3 id="no-show-dialog-title">Record no-show?</h3>
        <p id="no-show-dialog-description">
          Patient: {appointment.patient?.name || 'Unknown patient'};{' '}
          {appointment.doctor.name} - {appointment.doctor.specialisation};{' '}
          {timezone
            ? formatClinicDateTime(appointment.startAt, timezone)
            : appointment.startAt}
        </p>
        <p>
          Record a no-show only after the arrival grace period has passed. The
          appointment history and its slot are kept for reporting.
        </p>
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="appointment-cancellation-actions">
          <button
            ref={closeButtonRef}
            type="button"
            className="secondary-button"
            onClick={onClose}
            disabled={submitting}
          >
            Keep appointment
          </button>
          <button type="submit" className="danger-button" disabled={submitting}>
            {submitting ? 'Recording...' : 'Confirm no-show'}
          </button>
        </div>
      </form>
    </dialog>
  )
}
