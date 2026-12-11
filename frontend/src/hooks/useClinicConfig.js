import { useEffect, useState } from 'react'
import { getClinicScheduleConfig } from '../services/scheduleApi'
import { requestErrorMessage } from '../utils/appointmentHelpers'

export function useClinicConfig() {
  const [timezone, setTimezone] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    getClinicScheduleConfig()
      .then((config) => {
        if (active) setTimezone(config.timezone)
      })
      .catch((requestError) => {
        if (active) setError(requestErrorMessage(requestError))
      })
    return () => {
      active = false
    }
  }, [])

  return { timezone, error }
}
