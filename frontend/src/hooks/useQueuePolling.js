import { useCallback, useEffect, useState } from 'react'

function isCanceled(error) {
  return error?.name === 'CanceledError' || error?.code === 'ERR_CANCELED'
}

function messageOf(error) {
  return (
    error?.response?.data?.error?.message
    || error?.message
    || 'Unable to refresh the queue.'
  )
}

/**
 * Reusable authorised queue polling hook.
 *
 * - one request at a time (overlapping ticks are skipped)
 * - the in-flight request is aborted on unmount/logout or when inputs change
 * - exposes `lastUpdatedAt` so views can show freshness/stale status
 * - `refresh()` re-fetches immediately after a mutation
 */
export function useQueuePolling(fetcher, { enabled = true, intervalMs = 5000 } = {}) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [lastUpdatedAt, setLastUpdatedAt] = useState(null)
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    if (!enabled) return undefined
    let active = true
    let inFlight = false
    let controller = null

    function poll() {
      if (inFlight) return
      inFlight = true
      controller = new AbortController()
      fetcher({ signal: controller.signal })
        .then((result) => {
          if (!active) return
          setData(result)
          setError('')
          setLastUpdatedAt(Date.now())
        })
        .catch((requestError) => {
          if (!active || isCanceled(requestError)) return
          setError(messageOf(requestError))
        })
        .finally(() => {
          inFlight = false
          if (active) setLoading(false)
        })
    }

    poll()
    const timer = setInterval(poll, intervalMs)
    return () => {
      active = false
      clearInterval(timer)
      controller?.abort()
    }
  }, [enabled, intervalMs, fetcher, refreshKey])

  const refresh = useCallback(() => setRefreshKey((current) => current + 1), [])

  return { data, error, loading, lastUpdatedAt, refresh }
}
