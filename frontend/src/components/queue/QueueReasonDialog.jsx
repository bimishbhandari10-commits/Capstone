import { useEffect, useRef, useState } from 'react'

/**
 * Accessible native dialog that collects a required reason before a queue
 * transition (skip or cancel). Mirrors the existing appointment dialogs.
 */
export default function QueueReasonDialog({
  title,
  description,
  confirmLabel,
  error,
  submitting,
  onClose,
  onConfirm,
}) {
  const dialogRef = useRef(null)
  const inputRef = useRef(null)
  const [reason, setReason] = useState('')

  useEffect(() => {
    const dialog = dialogRef.current
    if (dialog && !dialog.open) dialog.showModal()
    inputRef.current?.focus()
  }, [])

  return (
    <dialog
      className="appointment-cancellation-dialog"
      ref={dialogRef}
      aria-labelledby="queue-reason-title"
      aria-describedby="queue-reason-description"
      onClose={onClose}
      onCancel={(event) => {
        if (submitting) event.preventDefault()
      }}
    >
      <form onSubmit={(event) => { event.preventDefault(); onConfirm(reason.trim()) }}>
        <h3 id="queue-reason-title">{title}</h3>
        <p id="queue-reason-description">{description}</p>
        <label htmlFor="queue-reason-input">Reason</label>
        <textarea
          id="queue-reason-input"
          ref={inputRef}
          maxLength={500}
          rows={3}
          value={reason}
          onChange={(event) => setReason(event.target.value)}
          required
        />
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="appointment-cancellation-actions">
          <button type="button" className="secondary-button" onClick={onClose} disabled={submitting}>
            Cancel
          </button>
          <button type="submit" className="danger-button" disabled={submitting || !reason.trim()}>
            {submitting ? 'Saving...' : confirmLabel}
          </button>
        </div>
      </form>
    </dialog>
  )
}
