const iconPaths = {
  appointments: [
    'M8 2v4',
    'M16 2v4',
    'M3 10h18',
    'M5 4h14a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Z',
  ],
  'arrow-right': [
    'M5 12h14',
    'M12 5l7 7-7 7',
  ],
  bell: [
    'M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9',
    'M13.73 21a2 2 0 0 1-3.46 0',
  ],
  calendar: [
    'M8 2v4',
    'M16 2v4',
    'M3 10h18',
    'M5 4h14a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Z',
  ],
  chart: [
    'M3 3v18h18',
    'M8 17v-6',
    'M13 17V9',
    'M18 17v-3',
  ],
  check: [
    'M20 6 9 17l-5-5',
  ],
  'check-circle': [
    'M22 11.08V12a10 10 0 1 1-5.93-9.14',
    'M22 4 12 14.01l-3-3',
  ],
  clock: [
    'M12 8v4l3 2',
    'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z',
  ],
  dashboard: [
    'M3 3h8v8H3z',
    'M13 3h8v5h-8z',
    'M13 10h8v11h-8z',
    'M3 13h8v8H3z',
  ],
  logout: [
    'M10 17l5-5-5-5',
    'M15 12H3',
    'M12 3h6a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-6',
  ],
  menu: [
    'M4 6h16',
    'M4 12h16',
    'M4 18h16',
  ],
  patients: [
    'M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2',
    'M10 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z',
    'M20 21v-2a4 4 0 0 0-3-3.87',
    'M16 3.13a4 4 0 0 1 0 7.75',
  ],
  pulse: [
    'M22 12h-4l-3 9L9 3l-3 9H2',
  ],
  schedule: [
    'M12 8v4l3 2',
    'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z',
  ],
  'trend-down': [
    'M22 17l-8.5-8.5-5 5L2 7',
    'M16 17h6v-6',
  ],
  'trend-up': [
    'M22 7l-8.5 8.5-5-5L2 17',
    'M16 7h6v6',
  ],
  'user-check': [
    'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2',
    'M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8Z',
    'M16 11l2 2 4-4',
  ],
  warning: [
    'M12 9v4',
    'M12 17h.01',
    'M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z',
  ],
}

export default function InterfaceIcon({ name, className = '' }) {
  const paths = iconPaths[name] || []

  return (
    <svg
      aria-hidden="true"
      className={className}
      fill="none"
      focusable="false"
      viewBox="0 0 24 24"
    >
      {paths.map((path) => <path d={path} key={path} />)}
    </svg>
  )
}
