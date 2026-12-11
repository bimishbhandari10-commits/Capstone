import { useCallback, useEffect, useState } from 'react'
import { getAppointments } from '../services/appointmentApi'
import { requestErrorMessage } from '../utils/appointmentHelpers'

export function useAppointments() {
  const [appointments, setAppointments] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    let active = true
    getAppointments({ page: 1, limit: 100 })
      .then((result) => {
        if (active) setAppointments(result.items)
      })
      .catch((requestError) => {
        if (active) setError(requestErrorMessage(requestError))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [refreshKey])

  const refresh = useCallback((clearError = true) => {
    setLoading(true)
    if (clearError) setError('')
    setRefreshKey((current) => current + 1)
  }, [])

  return { appointments, loading, error, refresh }
}
