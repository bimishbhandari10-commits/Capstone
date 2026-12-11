import { useEffect, useRef, useState } from 'react'
import AvailableSlotPicker from '../schedules/AvailableSlotPicker'
import { formatClinicDateTime } from '../../services/scheduleApi'

export default function AppointmentRescheduleDialog({
  appointment,
  timezone,
  error,
  submitting,
  refreshKey,
  onClose,
  onConfirm,
}) {
  const dialogRef = useRef(null)
  const [selectedSlot, setSelectedSlot] = useState(null)

  useEffect(() => {
    const dialog = dialogRef.current
    if (dialog && !dialog.open) dialog.showModal()
  }, [])

  function submitReschedule(event) {
    event.preventDefault()
    if (selectedSlot) onConfirm(selectedSlot.slotId)
  }

  return (
    <dialog
      className="appointment-reschedule-dialog"
      ref={dialogRef}
      aria-labelledby="reschedule-dialog-title"
      aria-describedby="reschedule-dialog-description"
      onClose={onClose}
      onCancel={(event) => {
        if (submitting) event.preventDefault()
      }}
    >
      <form onSubmit={submitReschedule}>
        <h3 id="reschedule-dialog-title">Reschedule appointment</h3>
        <p id="reschedule-dialog-description">
          Current appointment: {timezone
            ? formatClinicDateTime(appointment.startAt, timezone)
            : appointment.startAt}
        </p>
        <p>
          New appointment:{' '}
          {selectedSlot && timezone
            ? formatClinicDateTime(selectedSlot.startAt, timezone)
            : selectedSlot?.startAt || 'Choose an available slot below.'}
        </p>
        {error && <p className="form-error" role="alert">{error}</p>}
        <AvailableSlotPicker
          value={selectedSlot?.slotId || ''}
          onChange={(slotId) => {
            if (!slotId) setSelectedSlot(null)
          }}
          onSlotSelect={setSelectedSlot}
          disabled={submitting}
          refreshKey={refreshKey}
          idPrefix="reschedule-slot"
        />
        <div className="appointment-reschedule-actions">
          <button type="button" className="secondary-button" onClick={onClose} disabled={submitting}>
            Keep current time
          </button>
          <button type="submit" className="primary-button" disabled={submitting || !selectedSlot}>
            {submitting ? 'Rescheduling...' : 'Confirm new time'}
          </button>
        </div>
      </form>
    </dialog>
  )
}
