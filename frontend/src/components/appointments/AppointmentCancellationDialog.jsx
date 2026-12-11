import { useEffect, useRef, useState } from 'react'
import { formatClinicDateTime } from '../../services/scheduleApi'

export default function AppointmentCancellationDialog({
  appointment,
  timezone,
  error,
  submitting,
  onClose,
  onConfirm,
}) {
  const dialogRef = useRef(null)
  const [reason, setReason] = useState('')

  useEffect(() => {
    const dialog = dialogRef.current
    if (dialog && !dialog.open) dialog.showModal()
  }, [])

  function submitCancellation(event) {
    event.preventDefault()
    onConfirm(reason.trim() || undefined)
  }

  return (
    <dialog
      className="appointment-cancellation-dialog"
      ref={dialogRef}
      aria-labelledby="cancellation-dialog-title"
      aria-describedby="cancellation-dialog-description"
      onClose={onClose}
      onCancel={(event) => {
        if (submitting) event.preventDefault()
      }}
    >
      <form onSubmit={submitCancellation}>
        <h3 id="cancellation-dialog-title">Cancel appointment?</h3>
        <p id="cancellation-dialog-description">
          Appointment {appointment.appointmentId} on{' '}
          {timezone
            ? formatClinicDateTime(appointment.startAt, timezone)
            : appointment.startAt}{' '}
          will be cancelled and its slot released.
        </p>
        {error && <p className="form-error" role="alert">{error}</p>}
        <label htmlFor="cancellation-reason">Reason (optional)</label>
        <textarea
          id="cancellation-reason"
          value={reason}
          onChange={(event) => setReason(event.target.value)}
          maxLength={500}
          rows={3}
          disabled={submitting}
        />
        <div className="appointment-cancellation-actions">
          <button type="button" className="secondary-button" onClick={onClose} disabled={submitting}>
            Keep appointment
          </button>
          <button type="submit" className="danger-button" disabled={submitting}>
            {submitting ? 'Cancelling...' : 'Confirm cancellation'}
          </button>
        </div>
      </form>
    </dialog>
  )
}
