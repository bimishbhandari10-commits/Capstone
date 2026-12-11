import { useEffect, useState } from 'react'
import { useAuth } from '../hooks/useAuth'
import { AppointmentList, ScheduleSummary } from '../components/dashboard/DashboardWidgets'
import PatientQueueCard from '../components/queue/PatientQueueCard'
import ActionTile from '../components/ui/ActionTile'
import Card from '../components/ui/Card'
import MiniBars from '../components/ui/MiniBars'
import StatCard from '../components/ui/StatCard'
import { getAppointments } from '../services/appointmentApi'
import { getDoctors } from '../services/directoryApi'
import {
  clinicDateNow,
  clinicDateTimeParts,
  formatClinicDateTime,
  getClinicScheduleConfig,
} from '../services/scheduleApi'

const roleContent = {
  patient: {
    description: 'Review your upcoming appointments or book a new visit.',
    appointmentTitle: 'Upcoming appointments',
    emptyMessage: 'No upcoming appointments in the next 30 days.',
    actions: [
      {
        to: '/patient/appointments',
        title: 'Book an appointment',
        description: 'Choose a doctor and an available time.',
        icon: 'appointments',
      },
    ],
  },
  receptionist: {
    description: "Review today's appointments and manage patient bookings.",
    appointmentTitle: "Today's appointments",
    emptyMessage: 'No appointments are scheduled for today.',
    actions: [
      {
        to: '/receptionist/appointments',
        title: 'Manage appointments',
        description: 'Book for a patient and review appointment details.',
        icon: 'appointments',
      },
      {
        to: '/receptionist/patients',
        title: 'Manage patients',
        description: 'Find patient records or register a patient.',
        icon: 'patients',
      },
    ],
  },
  doctor: {
    description: "Review today's appointments and manage your schedule.",
    appointmentTitle: "Today's appointments",
    emptyMessage: 'No appointments are scheduled for today.',
    actions: [
      {
        to: '/doctor/appointments',
        title: 'My appointments',
        description: 'Review appointments assigned to you.',
        icon: 'appointments',
      },
      {
        to: '/doctor/schedule',
        title: 'Manage my schedule',
        description: 'Publish and update your available appointment times.',
        icon: 'schedule',
      },
    ],
  },
  administrator: {
    description: 'Review clinic scheduling information and manage doctor schedules.',
    actions: [
      {
        to: '/administrator/schedules',
        title: 'Manage schedules',
        description: 'Review and update active doctor schedules.',
        icon: 'schedule',
      },
    ],
  },
}

function addClinicDays(clinicDate, days) {
  const [year, month, day] = clinicDate.split('-').map(Number)
  const result = new Date(Date.UTC(year, month - 1, day))
  result.setUTCDate(result.getUTCDate() + days)
  return result.toISOString().slice(0, 10)
}

function clinicTodayLabel(timezone) {
  return new Intl.DateTimeFormat(undefined, {
    timeZone: timezone,
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  }).format(new Date())
}

async function loadDashboardData(role) {
  const schedule = await getClinicScheduleConfig()
  const base = {
    timezone: schedule.timezone,
    schedule,
    todayLabel: clinicTodayLabel(schedule.timezone),
  }

  if (role === 'administrator') {
    const doctors = await getDoctors()
    return { ...base, doctors }
  }

  const today = clinicDateNow(schedule.timezone)
  const isPatient = role === 'patient'
  const result = await getAppointments(isPatient
    ? {
        startDate: today,
        endDate: addClinicDays(today, 30),
        status: 'BOOKED',
        page: 1,
        limit: 100,
      }
    : {
        startDate: today,
        endDate: today,
        page: 1,
        limit: 100,
      })

  if (isPatient) {
    const upcoming = result.items
      .filter((appointment) => Date.parse(appointment.startAt) > Date.now())
      .sort((left, right) => Date.parse(left.startAt) - Date.parse(right.startAt))
    return {
      ...base,
      appointments: upcoming.slice(0, 5),
      upcomingCount: upcoming.length,
    }
  }

  return {
    ...base,
    todayAppointments: result.items,
    appointments: result.items.slice(0, 5),
  }
}

function countByStatus(appointments) {
  return appointments.reduce((counts, appointment) => {
    counts[appointment.status] = (counts[appointment.status] || 0) + 1
    return counts
  }, {})
}

function hourlyBuckets(appointments, schedule, timezone) {
  const startHour = Number(schedule.openTime.split(':')[0])
  const endHour = Number(schedule.closeTime.split(':')[0])
  const buckets = []
  for (let hour = startHour; hour < endHour; hour += 1) {
    buckets.push({ label: String(hour).padStart(2, '0'), value: 0 })
  }
  for (const appointment of appointments) {
    const { time } = clinicDateTimeParts(appointment.startAt, timezone)
    const index = Number(time.split(':')[0]) - startHour
    if (index >= 0 && index < buckets.length) buckets[index].value += 1
  }
  return buckets
}

function buildStats(role, data, timezone) {
  if (role === 'administrator') {
    const { schedule, doctors } = data
    return [
      {
        label: 'Active doctors',
        value: doctors.length,
        detail: 'In the current directory',
        icon: 'patients',
        tone: 'brand',
      },
      {
        label: 'Open hours',
        value: `${schedule.openTime}–${schedule.closeTime}`,
        detail: schedule.timezone,
        icon: 'clock',
        tone: 'info',
      },
      {
        label: 'Operating days',
        value: `${schedule.operatingDayNames.length} days`,
        detail: schedule.operatingDayNames.map((day) => day.slice(0, 3)).join(', '),
        icon: 'calendar',
        tone: 'success',
      },
      {
        label: 'Slot length',
        value: `${schedule.slotDurationMinutes} min`,
        detail: 'Per appointment',
        icon: 'schedule',
        tone: 'info',
      },
    ]
  }

  if (role === 'patient') {
    const next = data.appointments[0]
    return [
      {
        label: 'Next appointment',
        value: next ? formatClinicDateTime(next.startAt, timezone) : 'None scheduled',
        detail: next
          ? `${next.doctor.name} · ${next.doctor.specialisation}`
          : 'Nothing in the next 30 days',
        icon: 'appointments',
        tone: 'brand',
      },
      {
        label: 'Upcoming visits',
        value: data.upcomingCount,
        detail: 'Booked in the next 30 days',
        icon: 'calendar',
        tone: 'info',
      },
    ]
  }

  const appointments = data.todayAppointments
  const counts = countByStatus(appointments)
  const booked = counts.BOOKED || 0
  const next = appointments
    .filter((appointment) => appointment.status === 'BOOKED')
    .sort((left, right) => Date.parse(left.startAt) - Date.parse(right.startAt))[0]

  if (role === 'doctor') {
    return [
      {
        label: "Today's appointments",
        value: appointments.length,
        detail: 'Assigned to you',
        icon: 'appointments',
        tone: 'brand',
      },
      {
        label: 'Completed',
        value: counts.COMPLETED || 0,
        detail: 'Visits finished today',
        icon: 'check-circle',
        tone: 'success',
      },
      {
        label: 'Upcoming',
        value: booked,
        detail: 'Still to be seen',
        icon: 'clock',
        tone: 'info',
      },
      {
        label: 'Next appointment',
        value: next ? clinicDateTimeParts(next.startAt, timezone).time : '—',
        detail: next ? next.patient?.name || 'Patient details unavailable' : 'No upcoming visit',
        icon: 'bell',
        tone: 'warning',
      },
    ]
  }

  return [
    {
      label: 'Appointments today',
      value: appointments.length,
      detail: 'All clinic bookings',
      icon: 'appointments',
      tone: 'brand',
    },
    {
      label: 'Checked in',
      value: counts.CHECKED_IN || 0,
      detail: 'Patients on site',
      icon: 'user-check',
      tone: 'success',
    },
    {
      label: 'Awaiting',
      value: booked,
      detail: 'Not checked in yet',
      icon: 'clock',
      tone: 'info',
    },
    {
      label: 'No-shows',
      value: counts.NO_SHOW || 0,
      detail: 'Missed today',
      icon: 'warning',
      tone: 'danger',
    },
  ]
}

function dashboardErrorMessage(error) {
  return error.response?.data?.error?.message || error.message || 'Unable to load dashboard data.'
}

function QuickActions({ actions }) {
  return (
    <Card icon="dashboard" title="Quick actions">
      <div className="dash-stack">
        {actions.map((action) => (
          <ActionTile
            description={action.description}
            icon={action.icon}
            key={action.to}
            title={action.title}
            to={action.to}
          />
        ))}
      </div>
    </Card>
  )
}

export default function RoleDashboard() {
  const { user } = useAuth()
  const role = user?.role
  const content = roleContent[role]
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!content) return undefined
    let active = true
    loadDashboardData(role)
      .then((result) => {
        if (active) setData(result)
      })
      .catch((requestError) => {
        if (active) setError(dashboardErrorMessage(requestError))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [content, role])

  if (!user || !content) return null

  const timezone = data?.timezone
  const todayLabel = data?.todayLabel
  const isStaff = role === 'receptionist' || role === 'doctor'

  return (
    <section className="dash-page">
      <div className="dash-hero">
        <div className="dash-hero-copy">
          <p className="dash-hero-eyebrow">SmartCare · {user.role}</p>
          <h2>Welcome back, {user.name}</h2>
          <p>{content.description}</p>
        </div>
        {todayLabel && (
          <div className="dash-hero-date">
            <span>Today</span>
            <strong>{todayLabel}</strong>
          </div>
        )}
      </div>

      {loading && (
        <>
          <p className="dash-muted" role="status">Loading dashboard...</p>
          <div className="stat-grid" aria-hidden="true">
            <div className="skeleton skeleton-stat" />
            <div className="skeleton skeleton-stat" />
            <div className="skeleton skeleton-stat" />
            <div className="skeleton skeleton-stat" />
          </div>
        </>
      )}

      {error && <p className="form-error" role="alert">{error}</p>}

      {!loading && !error && data && (
        <>
          <div className="stat-grid">
            {buildStats(role, data, timezone).map((stat) => (
              <StatCard key={stat.label} {...stat} />
            ))}
          </div>

          <div className="dash-grid">
            <div className="dash-stack">
              {role === 'administrator' ? (
                <Card icon="schedule" title="Clinic schedule">
                  <ScheduleSummary schedule={data.schedule} />
                </Card>
              ) : (
                <Card icon="appointments" title={content.appointmentTitle}>
                  <AppointmentList
                    appointments={data.appointments}
                    emptyMessage={content.emptyMessage}
                    role={role}
                    timezone={timezone}
                  />
                </Card>
              )}

              {isStaff && (
                <Card icon="chart" title="Appointments by hour">
                  <MiniBars
                    data={hourlyBuckets(data.todayAppointments, data.schedule, timezone)}
                    label="Appointments distributed across today's clinic hours"
                  />
                </Card>
              )}

              {role === 'patient' && <PatientQueueCard timezone={timezone} />}
            </div>

            <div className="dash-stack">
              <QuickActions actions={content.actions} />
            </div>
          </div>
        </>
      )}
    </section>
  )
}
