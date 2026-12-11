import { createBrowserRouter, RouterProvider } from 'react-router-dom'
import Layout from '../components/layout/Layout'
import HomePage from '../pages/HomePage'
import LoginPage from '../pages/auth/LoginPage'
import RegisterPage from '../pages/auth/RegisterPage'
import RoleDashboard from '../pages/RoleDashboard'
import PatientManagementPage from '../pages/receptionist/PatientManagementPage'
import QueueManagementPage from '../pages/receptionist/QueueManagementPage'
import DoctorQueue from '../pages/doctor/DoctorQueue'
import DoctorSchedulePage from '../pages/doctor/DoctorSchedulePage'
import AdminSchedulesPage from '../pages/admin/AdminSchedulesPage'
import AppointmentManagementPage from '../pages/appointments/AppointmentManagementPage'
import ProtectedRoute from '../components/auth/ProtectedRoute'
import { useAuth } from '../hooks/useAuth'
import { Navigate } from 'react-router-dom'

function DashboardRedirect() {
  const { user, loading } = useAuth()
  if (loading) return <p role="status">Restoring session...</p>
  if (!user) return <Navigate to="/login" replace />
  return <Navigate to={`/${user.role}`} replace />
}

const router = createBrowserRouter([
  {
    path: '/',
    element: <Layout />,
    children: [
      { index: true, element: <HomePage /> },
      { path: 'login', element: <LoginPage /> },
      { path: 'register', element: <RegisterPage /> },
      { path: 'dashboard', element: <DashboardRedirect /> },
      {
        path: 'patient',
        element: <ProtectedRoute roles={['patient']}><RoleDashboard /></ProtectedRoute>,
      },
      {
        path: 'patient/appointments',
        element: <ProtectedRoute roles={['patient']}><AppointmentManagementPage role="patient" /></ProtectedRoute>,
      },
      {
        path: 'receptionist',
        element: <ProtectedRoute roles={['receptionist']}><RoleDashboard /></ProtectedRoute>,
      },
      {
        path: 'receptionist/appointments',
        element: <ProtectedRoute roles={['receptionist']}><AppointmentManagementPage role="receptionist" /></ProtectedRoute>,
      },
      {
        path: 'receptionist/patients',
        element: <ProtectedRoute roles={['receptionist']}><PatientManagementPage /></ProtectedRoute>,
      },
      {
        path: 'receptionist/queue',
        element: <ProtectedRoute roles={['receptionist']}><QueueManagementPage /></ProtectedRoute>,
      },
      {
        path: 'doctor/schedule',
        element: <ProtectedRoute roles={['doctor']}><DoctorSchedulePage /></ProtectedRoute>,
      },
      {
        path: 'doctor/queue',
        element: <ProtectedRoute roles={['doctor']}><DoctorQueue /></ProtectedRoute>,
      },
      {
        path: 'doctor/appointments',
        element: <ProtectedRoute roles={['doctor']}><AppointmentManagementPage role="doctor" /></ProtectedRoute>,
      },
      {
        path: 'administrator/schedules',
        element: <ProtectedRoute roles={['administrator']}><AdminSchedulesPage /></ProtectedRoute>,
      },
      {
        path: 'doctor',
        element: <ProtectedRoute roles={['doctor']}><RoleDashboard /></ProtectedRoute>,
      },
      {
        path: 'administrator',
        element: <ProtectedRoute roles={['administrator']}><RoleDashboard /></ProtectedRoute>,
      },
    ],
  },
])

export default function AppRoutes() {
  return <RouterProvider router={router} />
}
