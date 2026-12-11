/**
 * Dependency-free bar chart. `data` is an array of { label, value } buckets.
 */
export default function MiniBars({ data, label }) {
  const max = Math.max(1, ...data.map((bucket) => bucket.value))
  const total = data.reduce((sum, bucket) => sum + bucket.value, 0)

  if (total === 0) {
    return <p className="mini-bars-empty">No appointments to chart yet.</p>
  }

  return (
    <div className="mini-bars" role="img" aria-label={label}>
      {data.map((bucket) => (
        <div className="mini-bars-column" key={bucket.label}>
          <div className="mini-bars-track" title={`${bucket.label}: ${bucket.value}`}>
            <span
              className="mini-bars-fill"
              style={{ height: `${Math.max(6, Math.round((bucket.value / max) * 100))}%` }}
            />
          </div>
          <span className="mini-bars-label">{bucket.label}</span>
        </div>
      ))}
    </div>
  )
}
