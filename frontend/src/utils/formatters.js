const IST_TIMEZONE = 'Asia/Kolkata'
const TIMEZONE_SUFFIX_RE = /(Z|[+-]\d{2}:?\d{2})$/i

const STATUS_LABELS = {
  packed: 'Packed',
  shipped: 'Shipped',
  delivered: 'Delivered',
  returned: 'Returned',
  open: 'Open',
  closed: 'Closed',
  delayed: 'Delayed',
  bm25_llm: 'BM25 + LLM',
  order_routing: 'Order Routing',
  no_context_fallback: 'Fallback',
  cache: 'Cache Hit',
}

function toFiniteNumber(value) {
  if (value === null || value === undefined || value === '') return null
  const num = Number(value)
  return Number.isFinite(num) ? num : null
}

/**
 * Format a numeric value as Indian Rupees (INR) using en-IN grouping.
 * @param {number|string|null|undefined} value
 * @param {{ decimals?: number }} [options]
 * @returns {string}
 */
export function formatCurrencyINR(value, { decimals = 0 } = {}) {
  const num = toFiniteNumber(value)
  if (num === null) return '—'

  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(num)
}

/**
 * Format a numeric value using Indian number grouping.
 * @param {number|string|null|undefined} value
 * @param {{ decimals?: number }} [options]
 * @returns {string}
 */
export function formatNumber(value, { decimals } = {}) {
  const num = toFiniteNumber(value)
  if (num === null) return '—'

  const options =
    typeof decimals === 'number'
      ? { minimumFractionDigits: decimals, maximumFractionDigits: decimals }
      : undefined

  return new Intl.NumberFormat('en-IN', options).format(num)
}

/**
 * Format a percentage value safely.
 * @param {number|string|null|undefined} value
 * @param {{ decimals?: number, isFraction?: boolean }} [options]
 * @returns {string}
 */
export function formatPercent(value, { decimals = 1, isFraction = false } = {}) {
  const num = toFiniteNumber(value)
  if (num === null) return '—'

  const scaled = isFraction ? num * 100 : num
  return `${scaled.toFixed(decimals)}%`
}

/**
 * Parse a backend ISO timestamp, treating naive timestamps as IST (+05:30),
 * and format it in Asia/Kolkata.
 * @param {string|null|undefined} value
 * @param {{ includeTime?: boolean }} [options]
 * @returns {string}
 */
export function formatTimestampIST(value, { includeTime = true } = {}) {
  if (typeof value !== 'string' || !value.trim()) return '—'

  const trimmed = value.trim()
  const normalized = TIMEZONE_SUFFIX_RE.test(trimmed)
    ? trimmed
    : `${trimmed}+05:30`

  const date = new Date(normalized)
  if (Number.isNaN(date.getTime())) return '—'

  const formatOptions = includeTime
    ? {
        timeZone: IST_TIMEZONE,
        day: '2-digit',
        month: 'short',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        hour12: true,
      }
    : {
        timeZone: IST_TIMEZONE,
        day: '2-digit',
        month: 'short',
        year: 'numeric',
      }

  const formatted = new Intl.DateTimeFormat('en-IN', formatOptions).format(date)
  return includeTime ? `${formatted} IST` : formatted
}

/**
 * Convert an internal status or route key into a human-readable label.
 * @param {string|null|undefined} status
 * @returns {string}
 */
export function formatStatusLabel(status) {
  if (typeof status !== 'string' || !status.trim()) return '—'

  const key = status.trim().toLowerCase()
  if (STATUS_LABELS[key]) return STATUS_LABELS[key]

  return key
    .replace(/[_-]+/g, ' ')
    .replace(/\b\w/g, (char) => char.toUpperCase())
}

/**
 * Format overdue days for delayed shipments, handling < 1 completed day overdue.
 * @param {number|string|null|undefined} daysOverdue
 * @returns {string}
 */
export function formatOverdueLabel(daysOverdue) {
  const num = toFiniteNumber(daysOverdue)
  if (num === null) return '—'

  const days = Math.floor(num)
  if (days < 0) return 'On time'
  if (days === 0) return '< 1 day overdue'
  if (days === 1) return '1 day overdue'
  return `${formatNumber(days)} days overdue`
}
