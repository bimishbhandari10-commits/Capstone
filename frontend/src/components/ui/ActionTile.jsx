import { Link } from 'react-router-dom'
import InterfaceIcon from '../layout/InterfaceIcon'

export default function ActionTile({ to, title, description, icon }) {
  return (
    <Link className="action-tile" to={to}>
      <span className="action-tile-icon" aria-hidden="true">
        <InterfaceIcon className="interface-icon" name={icon} />
      </span>
      <span className="action-tile-copy">
        <strong>{title}</strong>
        <span>{description}</span>
      </span>
      <InterfaceIcon className="interface-icon action-tile-arrow" name="arrow-right" />
    </Link>
  )
}
