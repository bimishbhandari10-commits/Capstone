import { useCallback, useMemo } from 'react'
import Card from '../ui/Card'
import EmptyState from '../ui/EmptyState'
import StatusBadge from '../ui/StatusBadge'
import QueueLiveStatus from './QueueLiveStatus'
import { useQueuePolling } from '../../hooks/useQueuePolling'
import { getAppointments } from '../../services/appointmentApi'
import { getAppointmentQueue } from '../../services/queueApi'
import { clinicDateNow } from '../../services/scheduleApi'

const STATE_HINTS = {
  WAITING: 'You are checked in — please wait to be called.',
  CALLED: 'You are being called — please go to the consultation room.',
  SERVING: 'You are in consultation.',
  COMPLETED: 'Your visit is complete.',
  SKIPPED: 'You were skipped — please speak to reception.',
  CANCELLED: 'This visit was cancelled.',
}

/**
 * Patient-facing live token view (F12). Polls the patient's own checked-in
 * appointment and shows only their token and state — never other patients.
 */
export default function PatientQueueCard({ timezone }) {
  const today = useMemo(() => (timezone ? clinicDateNow(timezone) : ''), [timezone])

  const fetchOwnToken = useCallback(async ({ signal }) => {
    const appointments = await getAppointments({
      startDate: today,
      endDate: today,
      status: 'CHECKED_IN',
      page: 1,
      limit: 1,
      signal,
    })
    const active = appointments.items[0]
    if (!active) return null
    return getAppointmentQueue(active.appointmentId, { signal })
  }, [today])

  const { data, error, loading, lastUpdatedAt, refresh } = useQueuePolling(fetchOwnToken, {
    enabled: Boolean(today),
  })

  return (
    <Card
      icon="pulse"
      title="Live queue status"
      action={
        <div className="queue-actions">
          <button type="button" className="secondary-button" onClick={refresh} disabled={!today}>
            Refresh
          </button>
        </div>
      }
    >
      <QueueLiveStatus lastUpdatedAt={lastUpdatedAt} stale={Boolean(error)} />
      {loading && !data && <p className="dash-muted" role="status">Checking your queue status...</p>}
      {!loading && !error && !data && (
        <EmptyState
          icon="clock"
          title="You are not in a queue"
          message="Once reception checks you in, your live token and status will appear here."
        />
      )}
      {error && !data && <p className="form-error" role="alert">{error}</p>}
      {data && (
        <div className="queue-active">
          <div className="queue-active-patient">
            <span className="appt-avatar" aria-hidden="true">{data.tokenNumber}</span>
            <div className="appt-copy">
              <strong>Token {data.tokenNumber}</strong>
              <span>{STATE_HINTS[data.state] || data.state}</span>
            </div>
          </div>
          <StatusBadge status={data.state} />
        </div>
      )}
    </Card>
  )
}
