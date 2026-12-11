import { NavLink } from 'react-router-dom'
import InterfaceIcon from './InterfaceIcon'
import { getRoleNavigation } from './roleNavigation'

export default function RoleSidebar({
  isOpen,
  onClose,
  onLogout,
  sidebarRef,
  user,
}) {
  const navigation = getRoleNavigation(user.role)

  return (
    <aside
      aria-label={`${user.role} portal`}
      className={`role-sidebar${isOpen ? ' role-sidebar--open' : ''}`}
      id="role-sidebar"
      ref={sidebarRef}
    >
      <div className="role-sidebar-brand">
        <span className="role-sidebar-mark" aria-hidden="true">S</span>
        <div>
          <strong>SmartCare</strong>
          <span>Clinic portal</span>
        </div>
      </div>

      <p className="role-sidebar-section-label">Workspace</p>
      <nav aria-label="Main navigation" className="role-sidebar-nav">
        {navigation.map((item) => (
          <NavLink
            className={({ isActive }) => (
              `role-sidebar-link${isActive ? ' role-sidebar-link--active' : ''}`
            )}
            end={item.end}
            key={item.to}
            onClick={() => onClose(isOpen)}
            to={item.to}
          >
            <InterfaceIcon className="interface-icon" name={item.icon} />
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="role-sidebar-account">
        <div className="role-sidebar-user">
          <span className="role-sidebar-avatar" aria-hidden="true">
            {user.name.trim().charAt(0).toUpperCase()}
          </span>
          <span className="role-sidebar-user-copy">
            <strong>{user.name}</strong>
            <span>{user.role}</span>
          </span>
        </div>
        <button className="role-sidebar-logout" onClick={onLogout} type="button">
          <InterfaceIcon className="interface-icon" name="logout" />
          <span>Log out</span>
        </button>
      </div>
    </aside>
  )
}
