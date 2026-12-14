const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api'
).replace(/\/+$/, '')

export class ApiError extends Error {
  constructor(message, { status = 0, isNetworkError = false } = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.isNetworkError = isNetworkError
  }
}

function extractErrorMessage(payload, status) {
  if (payload && typeof payload.detail === 'string' && payload.detail.trim()) {
    return payload.detail.trim()
  }

  if (payload && Array.isArray(payload.detail) && payload.detail.length > 0) {
    const first = payload.detail[0]
    if (first && typeof first.msg === 'string' && first.msg.trim()) {
      return first.msg.trim()
    }
  }

  if (status === 422) {
    return 'Please enter a valid question (1–1000 characters).'
  }
  if (status === 503) {
    return 'Brew Buddy AI service is currently unavailable. Please try again shortly.'
  }
  if (status === 502) {
    return 'Brew Buddy encountered an upstream AI service issue. Please try again.'
  }
  if (status >= 500) {
    return 'An unexpected server error occurred. Please try again.'
  }

  return `Request failed with status ${status}.`
}

/**
 * Reusable JSON API request helper with safe error normalization.
 * @param {string} path
 * @param {{ method?: string, body?: unknown, signal?: AbortSignal, headers?: Record<string, string> }} [options]
 * @returns {Promise<any>}
 */
export async function apiRequest(
  path,
  { method = 'GET', body, signal, headers = {} } = {},
) {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  const requestHeaders = {
    Accept: 'application/json',
    ...headers,
  }

  const init = {
    method,
    signal,
    headers: requestHeaders,
  }

  if (body !== undefined) {
    requestHeaders['Content-Type'] = 'application/json'
    init.body = JSON.stringify(body)
  }

  let response
  try {
    response = await fetch(`${API_BASE_URL}${normalizedPath}`, init)
  } catch (err) {
    if (err?.name === 'AbortError') {
      throw err
    }
    throw new ApiError(
      'Unable to reach the Daily Brew server. Please ensure the backend API is running and try again.',
      { status: 0, isNetworkError: true },
    )
  }

  let payload = null
  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    try {
      payload = await response.json()
    } catch {
      payload = null
    }
  }

  if (!response.ok) {
    throw new ApiError(extractErrorMessage(payload, response.status), {
      status: response.status,
    })
  }

  return payload
}

/**
 * Fetch the backend API health status.
 * @param {AbortSignal} [signal] Optional abort signal for request cancellation.
 * @returns {Promise<{ status: string, service: string }>}
 */
export async function getHealth(signal) {
  return apiRequest('/health', { signal })
}

/**
 * Submit a customer question (with optional bounded history) to Brew Buddy (POST /api/chat).
 * Supports both `askBrewBuddy(question, signal)` and `askBrewBuddy(question, { history, signal })`.
 * @param {string} question
 * @param {AbortSignal | { history?: Array<{ role: 'user'|'assistant', text: string }>, signal?: AbortSignal }} [optionsOrSignal]
 */
export async function askBrewBuddy(question, optionsOrSignal) {
  let signal
  let history

  if (optionsOrSignal && typeof optionsOrSignal === 'object') {
    if (
      typeof AbortSignal !== 'undefined' &&
      optionsOrSignal instanceof AbortSignal
    ) {
      signal = optionsOrSignal
    } else if ('aborted' in optionsOrSignal && !('history' in optionsOrSignal)) {
      signal = optionsOrSignal
    } else {
      signal = optionsOrSignal.signal
      history = optionsOrSignal.history
    }
  }

  const body = { question }
  if (Array.isArray(history) && history.length > 0) {
    body.history = history
  }

  return apiRequest('/chat', {
    method: 'POST',
    body,
    signal,
  })
}

/**
 * Fetch aggregated support operations KPIs (GET /api/support/summary).
 * @param {AbortSignal} [signal]
 * @returns {Promise<{
 *   as_of: string,
 *   total_customers: number,
 *   total_orders: number,
 *   total_order_value: number,
 *   currency: string,
 *   order_status_counts: { packed: number, shipped: number, delivered: number, returned: number },
 *   total_tickets: number,
 *   open_tickets: number,
 *   closed_tickets: number,
 *   delayed_shipments: number,
 *   customers_with_multiple_open_tickets: number
 * }>}
 */
export async function getSupportSummary(signal) {
  return apiRequest('/support/summary', { signal })
}

/**
 * Search customer by exact phone, order ID, or AWB (GET /api/orders/search).
 * @param {string} query
 * @param {AbortSignal} [signal]
 */
export async function searchCustomerOrders(query, signal) {
  const params = new URLSearchParams({ q: query })
  return apiRequest(`/orders/search?${params.toString()}`, { signal })
}

/**
 * Fetch paginated delayed shipments (GET /api/orders/delayed).
 * @param {number} [page=1]
 * @param {number} [pageSize=20]
 * @param {AbortSignal} [signal]
 */
export async function getDelayedShipments(page = 1, pageSize = 20, signal) {
  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  })
  return apiRequest(`/orders/delayed?${params.toString()}`, { signal })
}

/**
 * Fetch paginated support tickets (GET /api/tickets).
 * @param {'open'|'closed'|'all'} [status='open']
 * @param {number} [page=1]
 * @param {number} [pageSize=20]
 * @param {AbortSignal} [signal]
 */
export async function getSupportTickets(
  status = 'open',
  page = 1,
  pageSize = 20,
  signal,
) {
  const params = new URLSearchParams({
    status,
    page: String(page),
    page_size: String(pageSize),
  })
  return apiRequest(`/tickets?${params.toString()}`, { signal })
}

/**
 * Fetch a single enriched support ticket by ID (GET /api/tickets/{ticket_id}).
 * @param {string} ticketId
 * @param {AbortSignal} [signal]
 */
export async function getSupportTicket(ticketId, signal) {
  return apiRequest(`/tickets/${encodeURIComponent(ticketId)}`, { signal })
}

/**
 * Fetch official 15-question benchmark analytics (GET /api/analytics).
 * @param {AbortSignal} [signal]
 */
export async function getAnalytics(signal) {
  return apiRequest('/analytics', { signal })
}
