/**
 * Renders queue freshness for a polling view. When a poll fails the view keeps
 * showing the last known data and this line switches to a stale warning.
 */
export default function QueueLiveStatus({ lastUpdatedAt, stale }) {
  if (!lastUpdatedAt && !stale) return null

  const label = lastUpdatedAt
    ? `updated ${new Date(lastUpdatedAt).toLocaleTimeString()}`
    : 'no successful update yet'

  return (
    <p className={`queue-live${stale ? ' queue-live--stale' : ''}`} role="status">
      {stale ? `Reconnecting — showing last known data (${label})` : `Live · ${label}`}
    </p>
  )
}
