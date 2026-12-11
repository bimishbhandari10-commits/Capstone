import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../../hooks/useAuth'
import StaffPortalLayout from './StaffPortalLayout'

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/login', { replace: true })
  }

  if (user) {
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
          <NavLink to="/">Home</NavLink>
          <NavLink to="/login">Login</NavLink>
          <NavLink to="/register">Register</NavLink>
        </nav>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
    </div>
  )
}
