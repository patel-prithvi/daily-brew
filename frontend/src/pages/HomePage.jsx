import { useEffect, useState } from 'react'
import { getHealth } from '../services/api'

export default function HomePage() {
  const [healthState, setHealthState] = useState({
    loading: true,
    data: null,
    error: null,
  })

  useEffect(() => {
    const controller = new AbortController()

    async function checkBackend() {
      try {
        const data = await getHealth(controller.signal)
        setHealthState({ loading: false, data, error: null })
      } catch (err) {
        if (err.name === 'AbortError') return
        setHealthState({
          loading: false,
          data: null,
          error: err.message || 'Unable to reach backend',
        })
      }
    }

    checkBackend()
    return () => controller.abort()
  }, [])

  return (
    <section className="space-y-4">
      <h1 className="text-2xl font-semibold">Home</h1>
      <div
        className="inline-block rounded-md border px-4 py-2 text-sm"
        role="status"
        aria-live="polite"
      >
        {healthState.loading && <span>Checking backend connection...</span>}
        {!healthState.loading && healthState.data && (
          <span>
            Backend connected ({healthState.data.service}:{' '}
            {healthState.data.status})
          </span>
        )}
        {!healthState.loading && healthState.error && (
          <span>Backend connection error: {healthState.error}</span>
        )}
      </div>
    </section>
  )
}
