const statusMeta = {
  BOOKED: { tone: 'info', label: 'Booked' },
  CHECKED_IN: { tone: 'success', label: 'Checked in' },
  COMPLETED: { tone: 'neutral', label: 'Completed' },
  CANCELLED: { tone: 'danger', label: 'Cancelled' },
  NO_SHOW: { tone: 'warning', label: 'No show' },
  WAITING: { tone: 'info', label: 'Waiting' },
  CALLED: { tone: 'warning', label: 'Called' },
  SERVING: { tone: 'success', label: 'Serving' },
  SKIPPED: { tone: 'danger', label: 'Skipped' },
}

export default function StatusBadge({ status }) {
  const meta = statusMeta[status] || {
    tone: 'neutral',
    label: status ? status.replaceAll('_', ' ') : 'Unknown',
  }

  return <span className={`status-badge status-badge--${meta.tone}`}>{meta.label}</span>
}
