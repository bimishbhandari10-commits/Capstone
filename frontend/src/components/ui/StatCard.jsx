import InterfaceIcon from '../layout/InterfaceIcon'

/**
 * KPI / metric card used across every role dashboard.
 * `tone` controls the accent stripe and icon colour.
 */
export default function StatCard({ label, value, detail, icon, tone = 'brand', trend }) {
  return (
    <article className={`stat-card stat-card--${tone}`}>
      <div className="stat-card-top">
        <span className="stat-card-icon" aria-hidden="true">
          <InterfaceIcon className="interface-icon" name={icon} />
        </span>
        {trend && (
          <span className={`stat-card-trend stat-card-trend--${trend.direction}`}>
            <InterfaceIcon
              className="interface-icon"
              name={trend.direction === 'down' ? 'trend-down' : 'trend-up'}
            />
            {trend.label}
          </span>
        )}
      </div>
      <p className="stat-card-value">{value}</p>
      <p className="stat-card-label">{label}</p>
      {detail && <p className="stat-card-detail">{detail}</p>}
    </article>
  )
}
