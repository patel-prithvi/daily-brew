const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'
).replace(/\/+$/, '')

/**
 * Fetch the backend API health status.
 * @param {AbortSignal} [signal] Optional abort signal for request cancellation.
 * @returns {Promise<{ status: string, service: string }>}
 */
export async function getHealth(signal) {
  const response = await fetch(`${API_BASE_URL}/health`, { signal })

  if (!response.ok) {
    throw new Error(`Health check failed with status ${response.status}`)
  }

  return response.json()
}
