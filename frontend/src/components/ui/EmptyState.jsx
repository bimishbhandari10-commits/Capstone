import InterfaceIcon from '../layout/InterfaceIcon'

export default function EmptyState({ icon = 'dashboard', title, message, action }) {
  return (
    <div className="empty-state">
      <span className="empty-state-icon" aria-hidden="true">
        <InterfaceIcon className="interface-icon" name={icon} />
      </span>
      {title && <strong>{title}</strong>}
      {message && <p>{message}</p>}
      {action}
    </div>
  )
}
