const navigationByRole = {
  patient: [
    { to: '/patient', label: 'Dashboard', icon: 'dashboard', end: true },
    { to: '/patient/appointments', label: 'Appointments', icon: 'appointments' },
  ],
  receptionist: [
    { to: '/receptionist', label: 'Dashboard', icon: 'dashboard', end: true },
    { to: '/receptionist/appointments', label: 'Appointments', icon: 'appointments' },
    { to: '/receptionist/patients', label: 'Patients', icon: 'patients' },
    { to: '/receptionist/queue', label: 'Queue', icon: 'pulse' },
  ],
  doctor: [
    { to: '/doctor', label: 'Dashboard', icon: 'dashboard', end: true },
    { to: '/doctor/appointments', label: 'Appointments', icon: 'appointments' },
    { to: '/doctor/schedule', label: 'My schedule', icon: 'schedule' },
    { to: '/doctor/queue', label: 'My queue', icon: 'pulse' },
  ],
  administrator: [
    { to: '/administrator', label: 'Dashboard', icon: 'dashboard', end: true },
    { to: '/administrator/schedules', label: 'Schedules', icon: 'schedule' },
  ],
}

export function getRoleNavigation(role) {
  return navigationByRole[role] || []
}
