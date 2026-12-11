import { useCallback, useEffect, useState } from 'react'
import { getPatients } from '../services/directoryApi'
import { requestErrorMessage } from '../utils/appointmentHelpers'

export function usePatients(receptionist) {
  const [search, setSearch] = useState('')
  const [submittedSearch, setSubmittedSearch] = useState('')
  const [refreshKey, setRefreshKey] = useState(0)
  const [patients, setPatients] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!receptionist) return undefined
    let active = true
    getPatients({ search: submittedSearch, page: 1, limit: 100 })
      .then((result) => {
        if (active) setPatients(result.items)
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
  }, [receptionist, submittedSearch, refreshKey])

  const searchPatients = useCallback(() => {
    setLoading(true)
    setError('')
    setSubmittedSearch(search)
    setRefreshKey((current) => current + 1)
  }, [search])

  const applySearch = useCallback((term) => {
    setSubmittedSearch(term)
    setRefreshKey((current) => current + 1)
  }, [])

  return {
    patients,
    setPatients,
    loading,
    error,
    search,
    setSearch,
    searchPatients,
    applySearch,
  }
}
