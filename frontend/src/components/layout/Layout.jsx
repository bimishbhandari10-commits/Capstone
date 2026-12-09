import { Outlet } from 'react-router-dom'

export default function Layout() {
  return (
    <div className="app-layout">
      <header className="app-header">
        <h1>Clinic Appointment System</h1>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
    </div>
  )
}
