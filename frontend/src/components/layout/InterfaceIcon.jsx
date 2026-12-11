const iconPaths = {
  appointments: [
    'M8 2v4',
    'M16 2v4',
    'M3 10h18',
    'M5 4h14a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Z',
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
  schedule: [
    'M12 8v4l3 2',
    'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z',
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
