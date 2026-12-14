import {
  AlertTriangle,
  ArrowRight,
  CalendarClock,
  IndianRupee,
  MessageSquareText,
  Package,
  RefreshCw,
  Search,
  Users,
  UsersRound,
} from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import Button from '../components/ui/Button'
import EmptyState from '../components/ui/EmptyState'
import ErrorBanner from '../components/ui/ErrorBanner'
import KpiCard from '../components/ui/KpiCard'
import LoadingSkeleton from '../components/ui/LoadingSkeleton'
import { getSupportSummary } from '../services/api'
import {
  formatCurrencyINR,
  formatNumber,
  formatPercent,
  formatTimestampIST,
} from '../utils/formatters'

const MAX_LOOKUP_LENGTH = 64

const ORDER_BREAKDOWN_META = [
  { key: 'delivered', label: 'Delivered', barClass: 'bg-forest' },
  { key: 'shipped', label: 'Shipped', barClass: 'bg-coffee' },
  { key: 'packed', label: 'Packed', barClass: 'bg-latte' },
  { key: 'returned', label: 'Returned', barClass: 'bg-red-700/80' },
]

function isValidSummaryPayload(data) {
  return (
    data &&
    typeof data === 'object' &&
    typeof data.total_orders === 'number' &&
    typeof data.total_customers === 'number' &&
    typeof data.total_tickets === 'number' &&
    data.order_status_counts &&
    typeof data.order_status_counts === 'object'
  )
}

export default function SupportDashboardPage() {
  const navigate = useNavigate()
  const [summary, setSummary] = useState(null)
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState(null)

  const [lookupQuery, setLookupQuery] = useState('')
  const [lookupError, setLookupError] = useState('')

  const abortControllerRef = useRef(null)
  const requestEpochRef = useRef(0)

  const fetchSummary = useCallback(async ({ isRefresh = false } = {}) => {
    abortControllerRef.current?.abort()
    const controller = new AbortController()
    abortControllerRef.current = controller
    const epoch = (requestEpochRef.current += 1)

    setError(null)
    if (isRefresh) {
      setRefreshing(true)
    } else {
      setLoading(true)
    }

    try {
      const data = await getSupportSummary(controller.signal)
      if (requestEpochRef.current !== epoch) return

      if (!isValidSummaryPayload(data)) {
        throw new Error('Received an invalid summary response from the server.')
      }

      setSummary(data)
    } catch (err) {
      if (err?.name === 'AbortError') return
      if (requestEpochRef.current !== epoch) return
      setError(err?.message || 'Unable to load support summary.')
    } finally {
      if (requestEpochRef.current === epoch) {
        setLoading(false)
        setRefreshing(false)
      }
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    abortControllerRef.current = controller
    const epoch = (requestEpochRef.current += 1)

    async function loadInitial() {
      try {
        const data = await getSupportSummary(controller.signal)
        if (requestEpochRef.current !== epoch) return

        if (!isValidSummaryPayload(data)) {
          throw new Error('Received an invalid summary response from the server.')
        }

        setSummary(data)
        setError(null)
      } catch (err) {
        if (err?.name === 'AbortError') return
        if (requestEpochRef.current !== epoch) return
        setError(err?.message || 'Unable to load support summary.')
      } finally {
        if (requestEpochRef.current === epoch) {
          setLoading(false)
        }
      }
    }

    loadInitial()
    return () => {
      controller.abort()
    }
  }, [])

  function handleLookupSubmit(event) {
    event.preventDefault()
    const trimmed = lookupQuery.trim()

    if (!trimmed) {
      setLookupError('Enter a customer phone number, order ID, or AWB.')
      return
    }
    if (trimmed.length > MAX_LOOKUP_LENGTH) {
      setLookupError(`Lookup query must be ${MAX_LOOKUP_LENGTH} characters or fewer.`)
      return
    }

    setLookupError('')
    navigate(`/support/orders?q=${encodeURIComponent(trimmed)}`)
  }

  const totalOrders = summary?.total_orders ?? 0
  const totalTickets = summary?.total_tickets ?? 0
  const openTickets = summary?.open_tickets ?? 0
  const closedTickets = summary?.closed_tickets ?? 0

  const openPct = totalTickets > 0 ? (openTickets / totalTickets) * 100 : 0
  const closedPct = totalTickets > 0 ? (closedTickets / totalTickets) * 100 : 0

  // SVG donut geometry (radius 44 -> circumference ~ 276.46)
  const radius = 44
  const circumference = 2 * Math.PI * radius
  const openStrokeLength =
    totalTickets > 0 ? (openTickets / totalTickets) * circumference : 0

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight text-espresso">
            Support overview
          </h2>
          <p className="mt-1 text-sm text-ink-muted">
            Monitor your orders and customer support activity.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {summary?.as_of && (
            <span className="inline-flex items-center gap-1.5 rounded-md border border-border bg-surface px-3 py-1.5 text-xs text-ink-muted">
              <CalendarClock className="h-3.5 w-3.5 text-coffee" aria-hidden="true" />
              <span>Snapshot: {formatTimestampIST(summary.as_of)}</span>
            </span>
          )}

          <Button
            variant="outline"
            size="sm"
            loading={refreshing}
            disabled={loading || refreshing}
            onClick={() => fetchSummary({ isRefresh: Boolean(summary) })}
          >
            {!refreshing && <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />}
            <span>Refresh</span>
          </Button>
        </div>
      </div>

      {/* Error state */}
      {error && (
        <ErrorBanner
          title="Unable to load support summary"
          message={error}
          onRetry={() => fetchSummary({ isRefresh: Boolean(summary) })}
          retryLabel="Retry"
        />
      )}

      {/* Initial loading state */}
      {loading && !summary && (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }, (_, index) => (
            <LoadingSkeleton key={index} variant="card" />
          ))}
        </div>
      )}

      {/* Loaded content */}
      {summary && (
        <>
          {/* KPI Cards */}
          <section aria-label="Key support metrics">
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              <KpiCard
                label="Total orders"
                value={formatNumber(summary.total_orders)}
                icon={Package}
              />
              <KpiCard
                label="Total customers"
                value={formatNumber(summary.total_customers)}
                icon={Users}
              />
              <KpiCard
                label="Open tickets"
                value={formatNumber(summary.open_tickets)}
                icon={MessageSquareText}
              />
              <KpiCard
                label="Delayed shipments"
                value={formatNumber(summary.delayed_shipments)}
                icon={AlertTriangle}
                description="Shipped more than 7 days before snapshot"
              />
              <KpiCard
                label="Total order value"
                value={formatCurrencyINR(summary.total_order_value)}
                icon={IndianRupee}
              />
              <KpiCard
                label="Customers with multiple open tickets"
                value={formatNumber(summary.customers_with_multiple_open_tickets)}
                icon={UsersRound}
              />
            </div>
          </section>

          {/* Zero-dataset empty state */}
          {totalOrders === 0 && totalTickets === 0 ? (
            <EmptyState
              icon={Package}
              heading="No order or ticket activity yet"
              description="The support database currently has zero orders and zero tickets."
            />
          ) : (
            <div className="grid gap-6 lg:grid-cols-12">
              {/* Order status breakdown */}
              <section
                aria-label="Order status breakdown"
                className="surface-card p-5 sm:p-6 lg:col-span-7"
              >
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <div>
                    <h3 className="text-base font-semibold text-espresso">
                      Order status breakdown
                    </h3>
                    <p className="mt-0.5 text-xs text-ink-muted">
                      Distribution across {formatNumber(totalOrders)} orders
                    </p>
                  </div>
                </div>

                {/* Stacked horizontal bar */}
                <div
                  role="img"
                  aria-label={`Order status breakdown across ${totalOrders} orders`}
                  className="mt-5 flex h-3 w-full overflow-hidden rounded-full bg-cream-muted"
                >
                  {totalOrders > 0 &&
                    ORDER_BREAKDOWN_META.map((item) => {
                      const count = summary.order_status_counts?.[item.key] ?? 0
                      const pct = (count / totalOrders) * 100
                      if (pct <= 0) return null
                      return (
                        <div
                          key={item.key}
                          style={{ width: `${pct}%` }}
                          className={item.barClass}
                          title={`${item.label}: ${formatNumber(count)} (${formatPercent(pct)})`}
                        />
                      )
                    })}
                </div>

                {/* Per-status rows */}
                <div className="mt-5 space-y-3.5">
                  {ORDER_BREAKDOWN_META.map((item) => {
                    const count = summary.order_status_counts?.[item.key] ?? 0
                    const pct = totalOrders > 0 ? (count / totalOrders) * 100 : 0
                    return (
                      <div key={item.key} className="space-y-1.5">
                        <div className="flex items-center justify-between gap-2 text-sm">
                          <div className="flex items-center gap-2">
                            <span
                              className={`h-2.5 w-2.5 shrink-0 rounded-full ${item.barClass}`}
                              aria-hidden="true"
                            />
                            <span className="font-medium text-ink">
                              {item.label}
                            </span>
                          </div>
                          <div className="flex items-baseline gap-2 text-xs sm:text-sm">
                            <span className="font-semibold text-espresso">
                              {formatNumber(count)}
                            </span>
                            <span className="w-12 text-right font-mono text-xs text-ink-muted">
                              {formatPercent(pct)}
                            </span>
                          </div>
                        </div>

                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-cream-muted">
                          <div
                            style={{ width: `${pct}%` }}
                            className={`h-full rounded-full ${item.barClass}`}
                          />
                        </div>
                      </div>
                    )
                  })}
                </div>
              </section>

              {/* Support ticket breakdown */}
              <section
                aria-label="Support ticket breakdown"
                className="surface-card flex flex-col justify-between p-5 sm:p-6 lg:col-span-5"
              >
                <div>
                  <h3 className="text-base font-semibold text-espresso">
                    Support ticket breakdown
                  </h3>
                  <p className="mt-0.5 text-xs text-ink-muted">
                    Open vs. closed tickets in the dataset
                  </p>
                </div>

                <div className="my-6 flex flex-col items-center justify-center gap-6 sm:flex-row lg:flex-col xl:flex-row">
                  <div className="relative h-32 w-32 shrink-0">
                    <svg
                      viewBox="0 0 120 120"
                      className="h-full w-full -rotate-90"
                      role="img"
                      aria-label={`Tickets: ${openTickets} open, ${closedTickets} closed out of ${totalTickets} total`}
                    >
                      <circle
                        cx="60"
                        cy="60"
                        r={radius}
                        fill="none"
                        stroke="var(--color-forest)"
                        strokeOpacity={totalTickets > 0 ? '0.85' : '0.2'}
                        strokeWidth="14"
                      />
                      {totalTickets > 0 && openStrokeLength > 0 && (
                        <circle
                          cx="60"
                          cy="60"
                          r={radius}
                          fill="none"
                          stroke="var(--color-coffee)"
                          strokeWidth="14"
                          strokeDasharray={`${openStrokeLength} ${circumference}`}
                        />
                      )}
                    </svg>
                    <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
                      <span className="text-xl font-semibold text-espresso">
                        {formatNumber(totalTickets)}
                      </span>
                      <span className="text-[11px] uppercase tracking-wider text-ink-muted">
                        Total
                      </span>
                    </div>
                  </div>

                  <dl className="w-full space-y-3 text-sm">
                    <div className="flex items-center justify-between gap-3 rounded-md border border-border bg-cream/60 px-3 py-2">
                      <dt className="flex items-center gap-2 font-medium text-ink">
                        <span
                          className="h-2.5 w-2.5 rounded-full bg-coffee"
                          aria-hidden="true"
                        />
                        <span>Open tickets</span>
                      </dt>
                      <dd className="flex items-baseline gap-2">
                        <span className="font-semibold text-espresso">
                          {formatNumber(openTickets)}
                        </span>
                        <span className="font-mono text-xs text-ink-muted">
                          {formatPercent(openPct)}
                        </span>
                      </dd>
                    </div>

                    <div className="flex items-center justify-between gap-3 rounded-md border border-border bg-cream/60 px-3 py-2">
                      <dt className="flex items-center gap-2 font-medium text-ink">
                        <span
                          className="h-2.5 w-2.5 rounded-full bg-forest"
                          aria-hidden="true"
                        />
                        <span>Closed tickets</span>
                      </dt>
                      <dd className="flex items-baseline gap-2">
                        <span className="font-semibold text-espresso">
                          {formatNumber(closedTickets)}
                        </span>
                        <span className="font-mono text-xs text-ink-muted">
                          {formatPercent(closedPct)}
                        </span>
                      </dd>
                    </div>
                  </dl>
                </div>
              </section>
            </div>
          )}

          {/* Needs attention + Quick order lookup */}
          <div className="grid gap-6 lg:grid-cols-12">
            {/* Needs attention */}
            <section
              aria-label="Needs attention"
              className="surface-card p-5 sm:p-6 lg:col-span-7"
            >
              <h3 className="text-base font-semibold text-espresso">
                Needs attention
              </h3>
              <p className="mt-0.5 text-xs text-ink-muted">
                Priority queues requiring support follow-up
              </p>

              <div className="mt-4 grid gap-4 sm:grid-cols-2">
                <div className="flex flex-col justify-between rounded-lg border border-border bg-cream/60 p-4">
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wide text-ink-muted">
                      Delayed shipments
                    </p>
                    <p className="mt-1 text-2xl font-semibold text-espresso">
                      {formatNumber(summary.delayed_shipments)}
                    </p>
                    <p className="mt-1 text-xs text-ink-muted">
                      Shipped orders older than 7 days from snapshot.
                    </p>
                  </div>
                  <Link
                    to="/support/orders?view=delayed"
                    className="mt-4 inline-flex items-center gap-1.5 text-sm font-medium text-espresso hover:text-coffee"
                  >
                    <span>View delayed shipments</span>
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </Link>
                </div>

                <div className="flex flex-col justify-between rounded-lg border border-border bg-cream/60 p-4">
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wide text-ink-muted">
                      Customers with multiple open tickets
                    </p>
                    <p className="mt-1 text-2xl font-semibold text-espresso">
                      {formatNumber(summary.customers_with_multiple_open_tickets)}
                    </p>
                    <p className="mt-1 text-xs text-ink-muted">
                      Repeat open inquiries across {formatNumber(openTickets)} open tickets.
                    </p>
                  </div>
                  <Link
                    to="/support/tickets?status=open"
                    className="mt-4 inline-flex items-center gap-1.5 text-sm font-medium text-espresso hover:text-coffee"
                  >
                    <span>Review tickets</span>
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </Link>
                </div>
              </div>
            </section>

            {/* Quick order lookup */}
            <section
              aria-label="Quick order lookup"
              className="surface-card p-5 sm:p-6 lg:col-span-5"
            >
              <h3 className="text-base font-semibold text-espresso">
                Quick order lookup
              </h3>
              <p className="mt-0.5 text-xs text-ink-muted">
                Search by customer phone number, order ID, or AWB.
              </p>

              <form onSubmit={handleLookupSubmit} className="mt-4 space-y-3" noValidate>
                <div>
                  <label htmlFor="quick-order-lookup" className="sr-only">
                    Customer phone, order ID, or AWB
                  </label>
                  <div className="relative">
                    <Search
                      className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-muted"
                      aria-hidden="true"
                    />
                    <input
                      id="quick-order-lookup"
                      type="text"
                      value={lookupQuery}
                      onChange={(e) => {
                        setLookupQuery(e.target.value)
                        if (lookupError) setLookupError('')
                      }}
                      placeholder="e.g. 9876500011, DB10233, or DL123456"
                      aria-invalid={Boolean(lookupError) || undefined}
                      className="input-base pl-9"
                    />
                  </div>
                  {lookupError && (
                    <p role="alert" className="mt-1.5 text-xs font-medium text-red-700">
                      {lookupError}
                    </p>
                  )}
                </div>

                <Button type="submit" variant="primary" className="w-full sm:w-auto">
                  <span>Find order</span>
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Button>
              </form>
            </section>
          </div>
        </>
      )}
    </div>
  )
}
