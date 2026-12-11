import { useEffect, useState } from 'react'
import DoctorDirectory from '../../components/doctors/DoctorDirectory'
import QueueEntryRow from '../../components/queue/QueueEntryRow'
import QueueReasonDialog from '../../components/queue/QueueReasonDialog'
import Card from '../../components/ui/Card'
import EmptyState from '../../components/ui/EmptyState'
import PageHeader from '../../components/ui/PageHeader'
import StatCard from '../../components/ui/StatCard'
import { getQueue, transitionQueueEntry } from '../../services/queueApi'
import { clinicDateNow, getClinicScheduleConfig } from '../../services/scheduleApi'
import { requestErrorMessage } from '../../utils/appointmentHelpers'

export default function QueueManagementPage() {
  const [timezone, setTimezone] = useState('')
  const [date, setDate] = useState('')
  const [doctorId, setDoctorId] = useState('')
  const [entries, setEntries] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [actionError, setActionError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [cancelTarget, setCancelTarget] = useState(null)
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    let active = true
    getClinicScheduleConfig()
      .then((config) => {
        if (!active) return
        setTimezone(config.timezone)
        setDate(clinicDateNow(config.timezone))
      })
      .catch((requestError) => {
        if (!active) return
        setError(requestErrorMessage(requestError))
        setLoading(false)
      })
    return () => { active = false }
  }, [])

  useEffect(() => {
    if (!date) return undefined
    let active = true
    getQueue({ date, doctorId: doctorId || undefined })
      .then((data) => {
        if (!active) return
        setEntries(data.items)
        setError('')
      })
      .catch((requestError) => {
        if (active) setError(requestErrorMessage(requestError))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [date, doctorId, refreshKey])

  const active = entries.filter((entry) => entry.state === 'CALLED' || entry.state === 'SERVING')
  const waiting = entries.filter((entry) => entry.state === 'WAITING')
  const skipped = entries.filter((entry) => entry.state === 'SKIPPED')
  const completed = entries.filter((entry) => entry.state === 'COMPLETED')
  const cancelled = entries.filter((entry) => entry.state === 'CANCELLED')

  async function runAction(action) {
    setBusy(true)
    setActionError('')
    setNotice('')
    try {
      await action()
      setRefreshKey((current) => current + 1)
    } catch (requestError) {
      setActionError(requestErrorMessage(requestError))
    } finally {
      setBusy(false)
    }
  }

  function cancelAction(entry) {
    return (
      <button
        type="button"
        className="danger-button"
        disabled={busy}
        onClick={() => { setActionError(''); setCancelTarget(entry) }}
      >
        Cancel
      </button>
    )
  }

  function handleCancel(entry, reason) {
    return runAction(async () => {
      const updated = await transitionQueueEntry(entry.queueId, {
        targetState: 'CANCELLED',
        expectedVersion: entry.version,
        reason,
      })
      setCancelTarget(null)
      setNotice(`Token ${updated.tokenNumber} was cancelled.`)
    })
  }

  return (
    <section className="queue-page">
      <PageHeader
        eyebrow="SmartCare · Reception"
        title="Queue"
        description="Monitor checked-in patients per doctor and cancel tokens when a visit cannot proceed."
        actions={
          <div className="queue-toolbar">
            <DoctorDirectory
              id="reception-queue-doctor"
              label="Doctor (all if none)"
              value={doctorId}
              onChange={(value) => {
                if (value === doctorId) return
                setLoading(true)
                setDoctorId(value)
              }}
            />
            <label htmlFor="reception-queue-date">
              Clinic date
              <input
                id="reception-queue-date"
                type="date"
                value={date}
                onChange={(event) => {
                  if (event.target.value === date) return
                  setLoading(true)
                  setDate(event.target.value)
                }}
                disabled={busy}
              />
            </label>
            <div className="queue-actions">
              <button
                type="button"
                className="secondary-button"
                onClick={() => { setLoading(true); setRefreshKey((current) => current + 1) }}
                disabled={loading || busy || !date}
              >
                Refresh
              </button>
            </div>
          </div>
        }
      />

      {actionError && !cancelTarget && <p className="form-error" role="alert">{actionError}</p>}
      {notice && <p className="form-success" role="status">{notice}</p>}
      {error && <p className="form-error" role="alert">{error}</p>}
      {loading && <p className="dash-muted" role="status">Loading queue...</p>}

      {!loading && !error && (
        <>
          <div className="stat-grid">
            <StatCard label="Waiting" value={waiting.length} detail="Checked in, not called" icon="clock" tone="info" />
            <StatCard label="Active" value={active.length} detail="Called or in consultation" icon="pulse" tone="brand" />
            <StatCard label="Completed" value={completed.length} detail="Finished visits" icon="check-circle" tone="success" />
            <StatCard label="Cancelled" value={cancelled.length} detail="Removed from queue" icon="warning" tone="danger" />
          </div>

          <Card icon="pulse" title={`Called / in consultation (${active.length})`}>
            {active.length === 0 ? (
              <EmptyState
                icon="pulse"
                title="No active patient"
                message="Called and in-consultation patients will appear here."
              />
            ) : (
              <ul className="appt-list">
                {active.map((entry) => (
                  <QueueEntryRow
                    entry={entry}
                    key={entry.queueId}
                    timezone={timezone}
                    actions={cancelAction(entry)}
                  />
                ))}
              </ul>
            )}
          </Card>

          <Card icon="clock" title={`Waiting patients (${waiting.length})`}>
            {waiting.length === 0 ? (
              <EmptyState
                icon="clock"
                title="No one waiting"
                message="Checked-in patients for this date will appear here in arrival order."
              />
            ) : (
              <ul className="appt-list">
                {waiting.map((entry) => (
                  <QueueEntryRow
                    entry={entry}
                    key={entry.queueId}
                    timezone={timezone}
                    actions={cancelAction(entry)}
                  />
                ))}
              </ul>
            )}
          </Card>

          {skipped.length > 0 && (
            <Card icon="warning" title={`Skipped (${skipped.length})`}>
              <ul className="appt-list">
                {skipped.map((entry) => (
                  <QueueEntryRow
                    entry={entry}
                    key={entry.queueId}
                    timezone={timezone}
                    actions={cancelAction(entry)}
                  />
                ))}
              </ul>
            </Card>
          )}
        </>
      )}

      {cancelTarget && (
        <QueueReasonDialog
          title={`Cancel token ${cancelTarget.tokenNumber}?`}
          description={`${cancelTarget.patient?.name || 'This patient'} will be removed from the queue and the linked appointment cancelled.`}
          confirmLabel="Confirm cancellation"
          error={actionError}
          submitting={busy}
          onClose={() => { setCancelTarget(null); setActionError('') }}
          onConfirm={(reason) => handleCancel(cancelTarget, reason)}
        />
      )}
    </section>
  )
}
