import { useCallback, useEffect, useMemo, useState } from 'react'
import api, { setCsrfToken } from '../services/api'
import { AuthContext } from './AuthContextStore'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const refreshSession = useCallback(async () => {
    try {
      await api.get('/auth/csrf').then(({ data }) => {
        setCsrfToken(data.data.csrfToken)
      })
      const { data } = await api.get('/auth/me')
      setUser(data.data.user)
    } catch (requestError) {
      setUser(null)
      setError(requestError.response?.data?.error?.message || 'Unable to restore session.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    const restoreTimer = window.setTimeout(() => {
      refreshSession()
    }, 0)
    return () => window.clearTimeout(restoreTimer)
  }, [refreshSession])

  const login = useCallback(async (email, password) => {
    setError('')
    try {
      const { data } = await api.post('/auth/login', { email, password })
      setUser(data.data.user)
      return data.data.user
    } catch (requestError) {
      throw requestError.response?.data?.error || {
        code: 'REQUEST_FAILED',
        message: 'Unable to log in.',
      }
    }
  }, [])

  const register = useCallback(async (payload) => {
    setError('')
    try {
      const { data } = await api.post('/auth/register', payload)
      return data.data.user
    } catch (requestError) {
      throw requestError.response?.data?.error || {
        code: 'REQUEST_FAILED',
        message: 'Unable to create account.',
      }
    }
  }, [])

  const logout = useCallback(async () => {
    setError('')
    try {
      await api.post('/auth/logout')
    } catch (requestError) {
      setError(requestError.response?.data?.error?.message || 'Unable to log out.')
    } finally {
      setUser(null)
    }
  }, [])

  const value = useMemo(
    () => ({ user, loading, error, login, register, logout, refreshSession }),
    [user, loading, error, login, register, logout, refreshSession],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
