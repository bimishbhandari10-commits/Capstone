import { useEffect, useState } from 'react'
import QueueEntryRow from '../../components/queue/QueueEntryRow'
import QueueReasonDialog from '../../components/queue/QueueReasonDialog'
import Card from '../../components/ui/Card'
import EmptyState from '../../components/ui/EmptyState'
import PageHeader from '../../components/ui/PageHeader'
import StatCard from '../../components/ui/StatCard'
import { callNext, getQueue, transitionQueueEntry } from '../../services/queueApi'
import { clinicDateNow, getClinicScheduleConfig } from '../../services/scheduleApi'
import { requestErrorMessage } from '../../utils/appointmentHelpers'

export default function DoctorQueue() {
  const [timezone, setTimezone] = useState('')
  const [date, setDate] = useState('')
  const [entries, setEntries] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [actionError, setActionError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)
  const [skipTarget, setSkipTarget] = useState(null)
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
    getQueue({ date })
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
  }, [date, refreshKey])

  const activeEntry = entries.find(
    (entry) => entry.state === 'CALLED' || entry.state === 'SERVING',
  ) || null
  const waiting = entries.filter((entry) => entry.state === 'WAITING')
  const skipped = entries.filter((entry) => entry.state === 'SKIPPED')
  const completed = entries.filter((entry) => entry.state === 'COMPLETED')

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

  function handleCallNext() {
    runAction(async () => {
      const entry = await callNext({ date })
      setNotice(`Now calling token ${entry.tokenNumber}.`)
    })
  }

  function handleTransition(entry, targetState, reason) {
    return runAction(async () => {
      const updated = await transitionQueueEntry(entry.queueId, {
        targetState,
        expectedVersion: entry.version,
        reason,
      })
      setSkipTarget(null)
      setNotice(`Token ${updated.tokenNumber} is now ${updated.state.toLowerCase()}.`)
    })
  }

  return (
    <section className="queue-page">
      <PageHeader
        eyebrow="SmartCare · Doctor"
        title="My queue"
        description="Call the next checked-in patient, then start, skip or complete each consultation."
        actions={
          <div className="queue-toolbar">
            <label htmlFor="doctor-queue-date">
              Clinic date
              <input
                id="doctor-queue-date"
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

      {actionError && !skipTarget && <p className="form-error" role="alert">{actionError}</p>}
      {notice && <p className="form-success" role="status">{notice}</p>}
      {error && <p className="form-error" role="alert">{error}</p>}
      {loading && <p className="dash-muted" role="status">Loading queue...</p>}

      {!loading && !error && (
        <>
          <div className="stat-grid">
            <StatCard label="Waiting" value={waiting.length} detail="Ready to be called" icon="clock" tone="info" />
            <StatCard
              label="In consultation"
              value={activeEntry ? 1 : 0}
              detail={activeEntry ? `Token ${activeEntry.tokenNumber}` : 'No active patient'}
              icon="pulse"
              tone="brand"
            />
            <StatCard label="Completed" value={completed.length} detail="Finished visits" icon="check-circle" tone="success" />
            <StatCard label="Skipped" value={skipped.length} detail="Awaiting requeue" icon="warning" tone="warning" />
          </div>

          <Card icon="user-check" title="Current patient">
            {activeEntry ? (
              <div className="queue-active">
                <div className="queue-active-patient">
                  <span className="appt-avatar" aria-hidden="true">{activeEntry.tokenNumber}</span>
                  <div className="appt-copy">
                    <strong>{activeEntry.patient?.name || 'Unknown patient'}</strong>
                    <span>Token {activeEntry.tokenNumber} · {activeEntry.state}</span>
                  </div>
                </div>
                <div className="queue-actions">
                  {activeEntry.state === 'CALLED' && (
                    <button
                      type="button"
                      className="primary-button"
                      disabled={busy}
                      onClick={() => handleTransition(activeEntry, 'SERVING')}
                    >
                      Start consultation
                    </button>
                  )}
                  {activeEntry.state === 'CALLED' && (
                    <button
                      type="button"
                      className="danger-button"
                      disabled={busy}
                      onClick={() => { setActionError(''); setSkipTarget(activeEntry) }}
                    >
                      Skip patient
                    </button>
                  )}
                  {activeEntry.state === 'SERVING' && (
                    <button
                      type="button"
                      className="primary-button"
                      disabled={busy}
                      onClick={() => handleTransition(activeEntry, 'COMPLETED')}
                    >
                      Complete consultation
                    </button>
                  )}
                </div>
              </div>
            ) : (
              <EmptyState
                icon="user-check"
                title="No patient in consultation"
                message="Call the next waiting patient to begin a consultation."
              />
            )}
          </Card>

          <Card
            icon="clock"
            title={`Waiting patients (${waiting.length})`}
            action={
              <div className="queue-actions">
                <button
                  type="button"
                  disabled={busy || Boolean(activeEntry) || waiting.length === 0}
                  onClick={handleCallNext}
                >
                  Call next
                </button>
              </div>
            }
          >
            {waiting.length === 0 ? (
              <EmptyState
                icon="clock"
                title="No one waiting"
                message="Checked-in patients for this date will appear here in arrival order."
              />
            ) : (
              <ul className="appt-list">
                {waiting.map((entry) => (
                  <QueueEntryRow entry={entry} key={entry.queueId} timezone={timezone} />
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
                    actions={
                      <button
                        type="button"
                        className="secondary-button"
                        disabled={busy || Boolean(activeEntry)}
                        onClick={() => handleTransition(entry, 'WAITING')}
                      >
                        Requeue
                      </button>
                    }
                  />
                ))}
              </ul>
            </Card>
          )}
        </>
      )}

      {skipTarget && (
        <QueueReasonDialog
          title={`Skip token ${skipTarget.tokenNumber}?`}
          description={`${skipTarget.patient?.name || 'This patient'} will be marked skipped and may be requeued later.`}
          confirmLabel="Confirm skip"
          error={actionError}
          submitting={busy}
          onClose={() => { setSkipTarget(null); setActionError('') }}
          onConfirm={(reason) => handleTransition(skipTarget, 'SKIPPED', reason)}
        />
      )}
    </section>
  )
}
