import { useCallback, useEffect, useRef, useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import InterfaceIcon from './InterfaceIcon'
import RoleSidebar from './RoleSidebar'
import { getRoleNavigation } from './roleNavigation'

function getPageTitle(pathname, role) {
  const activeItem = getRoleNavigation(role)
    .filter((item) => pathname === item.to || pathname.startsWith(`${item.to}/`))
    .sort((left, right) => right.to.length - left.to.length)[0]

  return activeItem?.label || 'Dashboard'
}

export default function StaffPortalLayout({ user, onLogout }) {
  const location = useLocation()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const menuButtonRef = useRef(null)
  const sidebarRef = useRef(null)
  const pageTitle = getPageTitle(location.pathname, user.role)

  const closeSidebar = useCallback((restoreFocus = false) => {
    setSidebarOpen(false)
    if (restoreFocus) menuButtonRef.current?.focus()
  }, [])

  useEffect(() => {
    if (!sidebarOpen) return undefined

    sidebarRef.current?.querySelector('a')?.focus()
    function handleKeyDown(event) {
      if (event.key === 'Escape') closeSidebar(true)
    }

    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [closeSidebar, sidebarOpen])

  return (
    <div className="staff-portal">
      <RoleSidebar
        isOpen={sidebarOpen}
        onClose={closeSidebar}
        onLogout={onLogout}
        sidebarRef={sidebarRef}
        user={user}
      />

      <div className="staff-portal-main">
        <header className="staff-portal-header">
          <button
            aria-controls="role-sidebar"
            aria-expanded={sidebarOpen}
            aria-label={sidebarOpen ? 'Close navigation' : 'Open navigation'}
            className="staff-menu-toggle"
            onClick={() => {
              if (sidebarOpen) closeSidebar(true)
              else setSidebarOpen(true)
            }}
            ref={menuButtonRef}
            type="button"
          >
            <InterfaceIcon className="interface-icon" name="menu" />
          </button>
          <div className="staff-page-heading">
            <span className="staff-page-eyebrow">{user.role}</span>
            <h1>{pageTitle}</h1>
          </div>
          <div className="staff-header-user">
            <span className="staff-header-user-name">{user.name}</span>
            <span className="staff-sidebar-avatar" aria-hidden="true">
              {user.name.trim().charAt(0).toUpperCase()}
            </span>
          </div>
        </header>

        {sidebarOpen && (
          <button
            aria-label="Dismiss navigation overlay"
            className="staff-sidebar-backdrop"
            onClick={() => closeSidebar(true)}
            type="button"
          />
        )}

        <main className="app-main app-main--staff" id="staff-main" tabIndex="-1">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
