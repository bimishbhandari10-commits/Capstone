import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../../hooks/useAuth'
import InterfaceIcon from './InterfaceIcon'
import StaffPortalLayout from './StaffPortalLayout'

const staffRoles = new Set(['administrator', 'doctor', 'receptionist'])

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/login', { replace: true })
  }

  if (user && staffRoles.has(user.role)) {
    return <StaffPortalLayout user={user} onLogout={handleLogout} />
  }

  return (
    <div className="app-layout">
      <header className="app-header">
        <div>
          <h1>SmartCare</h1>
          <p>Clinic Appointment System</p>
        </div>
        <nav aria-label="Primary navigation">
          {!user ? (
            <>
              <NavLink to="/">Home</NavLink>
              <NavLink to="/login">Login</NavLink>
              <NavLink to="/register">Register</NavLink>
            </>
          ) : (
            <>
              <NavLink end to="/patient">
                <InterfaceIcon className="interface-icon" name="dashboard" />
                <span>Dashboard</span>
              </NavLink>
              <NavLink to="/patient/appointments">
                <InterfaceIcon className="interface-icon" name="appointments" />
                <span>Appointments</span>
              </NavLink>
              <button type="button" onClick={handleLogout}>
                <InterfaceIcon className="interface-icon" name="logout" />
                <span>Log out</span>
              </button>
            </>
          )}
        </nav>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
    </div>
  )
}
