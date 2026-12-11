import { clinicDateTimeParts } from '../../services/scheduleApi'
import StatusBadge from '../ui/StatusBadge'

function timeOf(timestamp, timezone) {
  return timestamp && timezone ? clinicDateTimeParts(timestamp, timezone).time : null
}

/**
 * Shared queue row used by the doctor and reception queue views. The optional
 * `actions` slot renders state-specific controls for the current viewer.
 */
export default function QueueEntryRow({ entry, timezone, actions }) {
  const checkedInAt = timeOf(entry.checkInAt, timezone)

  return (
    <li className="appt-item">
      <div className="appt-main">
        <span className="appt-avatar" aria-hidden="true">{entry.tokenNumber}</span>
        <div className="appt-copy">
          <strong>{entry.patient?.name || 'Unknown patient'}</strong>
          <span>
            Token {entry.tokenNumber} · {entry.doctor?.name || 'Assigned doctor'}
            {checkedInAt ? ` · checked in ${checkedInAt}` : ''}
          </span>
        </div>
      </div>
      <div className="appt-meta">
        <StatusBadge status={entry.state} />
        {actions && <div className="queue-actions">{actions}</div>}
      </div>
    </li>
  )
}
