import { useCallback, useState } from 'react'
import { getAppointment } from '../services/appointmentApi'
import { requestErrorMessage } from '../utils/appointmentHelpers'

export function useAppointmentDetails() {
  const [selectedDetails, setSelectedDetails] = useState(null)
  const [error, setError] = useState('')
  const [loadingId, setLoadingId] = useState(null)

  async function showDetails(appointmentId) {
    setError('')
    setLoadingId(appointmentId)
    try {
      setSelectedDetails(await getAppointment(appointmentId))
    } catch (requestError) {
      setSelectedDetails(null)
      setError(requestErrorMessage(requestError))
    } finally {
      setLoadingId(null)
    }
  }

  const updateIfSelected = useCallback((appointment) => {
    setSelectedDetails((current) => (
      current?.appointmentId === appointment.appointmentId ? appointment : current
    ))
  }, [])

  const dismiss = useCallback(() => {
    setSelectedDetails(null)
    setError('')
  }, [])

  return { selectedDetails, error, loadingId, showDetails, updateIfSelected, dismiss }
}
