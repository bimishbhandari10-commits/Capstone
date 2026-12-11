import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import {
  AppointmentList,
  DashboardPanel,
  DashboardStatCard,
} from '../components/dashboard/DashboardWidgets'
import InterfaceIcon from '../components/layout/InterfaceIcon'
import { getAppointments } from '../services/appointmentApi'
import { getDoctors } from '../services/directoryApi'
import {
  clinicDateNow,
  formatClinicDateTime,
  getClinicScheduleConfig,
} from '../services/scheduleApi'

const roleContent = {
  patient: {
    title: 'Patient dashboard',
    description: 'Review upcoming appointments or book a visit.',
    appointmentTitle: 'Upcoming appointments',
    emptyMessage: 'No upcoming appointments found in the next 30 days.',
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
    title: 'Receptionist dashboard',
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
    title: 'Doctor dashboard',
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
    title: 'Administrator dashboard',
    description: 'Review clinic scheduling information and manage schedules.',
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

async function loadDashboardData(role) {
  const config = await getClinicScheduleConfig()
  if (role === 'administrator') {
    const doctors = await getDoctors()
    return { timezone: config.timezone, schedule: config, activeDoctorCount: doctors.length }
  }

  const today = clinicDateNow(config.timezone)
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
        limit: 5,
      })

  const appointments = isPatient
    ? result.items
      .filter((appointment) => Date.parse(appointment.startAt) > Date.now())
      .sort((left, right) => Date.parse(left.startAt) - Date.parse(right.startAt))
      .slice(0, 3)
    : result.items.slice(0, 3)

  return {
    timezone: config.timezone,
    appointments,
    appointmentCount: isPatient ? null : result.pagination.total,
  }
}

function dashboardErrorMessage(error) {
  return error.response?.data?.error?.message || error.message || 'Unable to load dashboard data.'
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

  const patientNextAppointment = role === 'patient' ? data?.appointments[0] : null
  const statValue = role === 'patient'
    ? patientNextAppointment
      ? formatClinicDateTime(patientNextAppointment.startAt, data.timezone)
      : 'None scheduled'
    : role === 'administrator'
      ? data?.activeDoctorCount ?? '-'
      : data?.appointmentCount ?? '-'
  const statLabel = role === 'patient'
    ? 'Next appointment'
    : role === 'administrator'
      ? 'Active doctors'
      : 'Appointments today'
  const statDetail = role === 'patient'
    ? patientNextAppointment
      ? `${patientNextAppointment.doctor.name} - ${patientNextAppointment.doctor.specialisation}`
      : 'Your next 30 days'
    : role === 'administrator'
      ? 'From the current active doctor directory'
      : 'All appointments in the clinic timezone'

  return (
    <section className="dashboard-page">
      <header className="dashboard-heading">
        <p className="dashboard-eyebrow">SmartCare</p>
        <h2>{content.title}</h2>
        <p>Welcome, {user.name}. {content.description}</p>
      </header>

      {loading && <p role="status">Loading dashboard...</p>}
      {error && <p className="form-error" role="alert">{error}</p>}

      {!loading && !error && data && (
        <>
          <div className="dashboard-overview-grid">
            <DashboardStatCard
              icon={role === 'administrator' ? 'patients' : 'appointments'}
              label={statLabel}
              value={statValue}
              detail={statDetail}
            />
            {role === 'administrator' && (
              <DashboardStatCard
                icon="schedule"
                label="Appointment schedule"
                value={`${data.schedule.openTime}-${data.schedule.closeTime}`}
                detail={`${data.schedule.operatingDayNames.join(', ')} | ${data.schedule.slotDurationMinutes}-minute slots | ${data.schedule.timezone}`}
              />
            )}
          </div>

          <div className="dashboard-content-grid">
            {role === 'administrator' ? (
              <DashboardPanel icon="schedule" title="Clinic schedule">
                <p>
                  Appointments run {data.schedule.openTime} to {data.schedule.closeTime}
                  {' '}on {data.schedule.operatingDayNames.join(', ')}.
                </p>
                <p>
                  Each appointment slot is {data.schedule.slotDurationMinutes} minutes.
                  {' '}Clinic timezone: {data.schedule.timezone}.
                </p>
              </DashboardPanel>
            ) : (
              <DashboardPanel icon="appointments" title={content.appointmentTitle}>
                <AppointmentList
                  appointments={data.appointments}
                  emptyMessage={content.emptyMessage}
                  role={role}
                  timezone={data.timezone}
                />
              </DashboardPanel>
            )}

            <DashboardPanel icon="dashboard" title="Quick actions">
              <div className="dashboard-action-list">
                {content.actions.map((action) => (
                  <Link
                    className="dashboard-action-card"
                    key={action.to}
                    to={action.to}
                  >
                    <span className="dashboard-action-heading">
                      <InterfaceIcon className="interface-icon" name={action.icon} />
                      <span>{action.title}</span>
                    </span>
                    <span>{action.description}</span>
                  </Link>
                ))}
              </div>
            </DashboardPanel>
          </div>
        </>
      )}
    </section>
  )
}
