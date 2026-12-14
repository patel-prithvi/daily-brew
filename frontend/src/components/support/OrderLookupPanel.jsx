import { Package, Search, User, X } from 'lucide-react'
import { useState } from 'react'
import Button from '../ui/Button'
import CopyButton from '../ui/CopyButton'
import EmptyState from '../ui/EmptyState'
import ErrorBanner from '../ui/ErrorBanner'
import LoadingSkeleton from '../ui/LoadingSkeleton'
import StatusBadge from '../ui/StatusBadge'
import {
  formatCurrencyINR,
  formatNumber,
  formatTimestampIST,
} from '../../utils/formatters'

const MAX_QUERY_LENGTH = 64

const EXAMPLE_IDENTIFIERS = [
  { label: 'Phone: 9876500011', value: '9876500011' },
  { label: 'Order ID: DB10231', value: 'DB10231' },
  { label: 'AWB: DL883201', value: 'DL883201' },
]

const MATCH_TYPE_LABELS = {
  phone: 'Phone',
  order_id: 'Order ID',
  awb: 'AWB',
}

export default function OrderLookupPanel({
  activeQuery,
  loading,
  error,
  notFound,
  result,
  onSearch,
  onClear,
  onRetry,
}) {
  const [inputValue, setInputValue] = useState(activeQuery || '')
  const [validationError, setValidationError] = useState('')

  function handleSubmit(event) {
    event.preventDefault()
    const trimmed = inputValue.trim()

    if (!trimmed) {
      setValidationError('Enter a customer phone number, order ID, or AWB.')
      return
    }
    if (trimmed.length > MAX_QUERY_LENGTH) {
      setValidationError(
        `Search query must be ${MAX_QUERY_LENGTH} characters or fewer.`,
      )
      return
    }

    setValidationError('')
    onSearch?.(trimmed)
  }

  function handleClear() {
    setInputValue('')
    setValidationError('')
    onClear?.()
  }

  const orders = result?.orders ?? []
  const totalOrderValue = orders.reduce(
    (sum, order) => sum + (Number(order.total) || 0),
    0,
  )

  return (
    <div className="space-y-6">
      {/* Search form */}
      <section aria-label="Customer order search" className="surface-card p-5 sm:p-6">
        <form onSubmit={handleSubmit} className="space-y-4" noValidate>
          <div>
            <label
              htmlFor="order-lookup-input"
              className="block text-sm font-medium text-espresso"
            >
              Customer phone, order ID, or AWB
            </label>
            <div className="mt-2 flex flex-col gap-2.5 sm:flex-row">
              <div className="relative min-w-0 flex-1">
                <Search
                  className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-muted"
                  aria-hidden="true"
                />
                <input
                  id="order-lookup-input"
                  type="text"
                  value={inputValue}
                  onChange={(e) => {
                    setInputValue(e.target.value)
                    if (validationError) setValidationError('')
                  }}
                  placeholder="Enter exact phone, order ID, or AWB..."
                  aria-invalid={Boolean(validationError) || undefined}
                  aria-describedby="order-lookup-hint"
                  className="input-base pl-9"
                />
              </div>

              <div className="flex items-center gap-2">
                <Button type="submit" variant="primary" loading={loading}>
                  <span>Search</span>
                </Button>
                {(inputValue || activeQuery) && (
                  <Button
                    type="button"
                    variant="outline"
                    onClick={handleClear}
                    disabled={loading}
                  >
                    <X className="h-4 w-4" aria-hidden="true" />
                    <span>Clear</span>
                  </Button>
                )}
              </div>
            </div>

            <div
              id="order-lookup-hint"
              className="mt-1.5 flex flex-wrap items-center justify-between gap-2 text-xs"
            >
              {validationError ? (
                <span role="alert" className="font-medium text-red-700">
                  {validationError}
                </span>
              ) : (
                <span className="text-ink-muted">
                  Exact match lookup across phone, order ID, and AWB (max{' '}
                  {MAX_QUERY_LENGTH} characters).
                </span>
              )}
              <span className="font-mono text-ink-muted">
                {inputValue.trim().length}/{MAX_QUERY_LENGTH}
              </span>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 pt-1">
            <span className="text-xs font-medium text-ink-muted">Examples:</span>
            {EXAMPLE_IDENTIFIERS.map((example) => (
              <button
                key={example.value}
                type="button"
                onClick={() => {
                  setInputValue(example.value)
                  setValidationError('')
                  onSearch?.(example.value)
                }}
                disabled={loading}
                className="rounded-md border border-border bg-cream px-2.5 py-1 text-xs font-medium text-espresso transition-colors hover:bg-cream-muted disabled:opacity-55"
              >
                {example.label}
              </button>
            ))}
          </div>
        </form>
      </section>

      {/* Initial state */}
      {!activeQuery && !loading && !error && !notFound && !result && (
        <EmptyState
          icon={Search}
          heading="Search for a customer or order"
          description="Enter a customer phone number, order ID, or AWB above to view the customer's summary and complete order history."
        />
      )}

      {/* Loading */}
      {loading && (
        <div className="space-y-4">
          <LoadingSkeleton variant="card" />
          <div className="surface-card p-5">
            <LoadingSkeleton lines={5} />
          </div>
        </div>
      )}

      {/* Error */}
      {!loading && error && (
        <ErrorBanner
          title="Order lookup failed"
          message={error}
          onRetry={onRetry}
          retryLabel="Retry search"
        />
      )}

      {/* Not found (404) */}
      {!loading && !error && notFound && (
        <EmptyState
          icon={Package}
          heading="No matching customer or order found"
          description={`No record matched "${activeQuery}". Check the exact phone number, order ID, or AWB and try again.`}
        />
      )}

      {/* Customer summary + Complete order history */}
      {!loading && !error && !notFound && result && (
        <div className="space-y-6">
          {/* Customer summary */}
          <section
            aria-label="Customer summary"
            className="surface-card p-5 sm:p-6"
          >
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="flex items-center gap-3">
                <div
                  className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-cream-muted text-espresso"
                  aria-hidden="true"
                >
                  <User className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="text-lg font-semibold text-espresso">
                    {result.customer?.customer_name || 'Unknown customer'}
                  </h3>
                  <p className="font-mono text-sm text-ink-muted">
                    {result.customer?.customer_phone || '—'}
                  </p>
                </div>
              </div>

              <span className="inline-flex items-center rounded-sm border border-border bg-cream-muted px-2.5 py-1 text-xs font-medium text-espresso">
                Matched by:{' '}
                {MATCH_TYPE_LABELS[result.matched_by] || result.matched_by}
              </span>
            </div>

            <dl className="mt-5 grid gap-4 border-t border-border pt-4 sm:grid-cols-2">
              <div>
                <dt className="text-xs font-medium uppercase tracking-wide text-ink-muted">
                  Total orders
                </dt>
                <dd className="mt-1 text-xl font-semibold text-espresso">
                  {formatNumber(result.total_orders)}
                </dd>
              </div>
              <div>
                <dt className="text-xs font-medium uppercase tracking-wide text-ink-muted">
                  Total order value
                </dt>
                <dd className="mt-1 text-xl font-semibold text-espresso">
                  {formatCurrencyINR(totalOrderValue)}
                </dd>
              </div>
            </dl>
          </section>

          {/* Complete order history */}
          <section aria-label="Customer order history" className="surface-card overflow-hidden">
            <div className="border-b border-border px-5 py-4 sm:px-6">
              <h3 className="text-base font-semibold text-espresso">
                Complete order history ({formatNumber(orders.length)})
              </h3>
              <p className="mt-0.5 text-xs text-ink-muted">
                Sorted newest first
              </p>
            </div>

            {orders.length === 0 ? (
              <div className="p-6">
                <EmptyState
                  icon={Package}
                  heading="No orders on file"
                  description="This customer has no recorded orders."
                />
              </div>
            ) : (
              <>
                {/* Desktop table */}
                <div className="hidden overflow-x-auto md:block">
                  <table className="w-full border-collapse text-left text-sm">
                    <thead>
                      <tr className="border-b border-border bg-cream/70 text-xs font-semibold uppercase tracking-wide text-ink-muted">
                        <th className="px-4 py-3">Order ID</th>
                        <th className="px-4 py-3">Created</th>
                        <th className="px-4 py-3">Status</th>
                        <th className="px-4 py-3">Items</th>
                        <th className="px-4 py-3">Total</th>
                        <th className="px-4 py-3">Courier &amp; AWB</th>
                        <th className="px-4 py-3">Pincode</th>
                        <th className="px-4 py-3">Shipped</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border">
                      {orders.map((order) => (
                        <tr key={order.order_id} className="hover:bg-cream/40">
                          <td className="whitespace-nowrap px-4 py-3.5 align-top">
                            <div className="flex items-center gap-1.5">
                              <span className="font-mono font-semibold text-espresso">
                                {order.order_id}
                              </span>
                              <CopyButton
                                text={order.order_id}
                                label="Copy"
                                variant="ghost"
                                size="sm"
                              />
                            </div>
                          </td>
                          <td className="whitespace-nowrap px-4 py-3.5 align-top text-xs text-ink-muted">
                            {formatTimestampIST(order.created_at)}
                          </td>
                          <td className="whitespace-nowrap px-4 py-3.5 align-top">
                            <StatusBadge status={order.status} />
                          </td>
                          <td className="max-w-xs break-words px-4 py-3.5 align-top text-ink">
                            {order.items || '—'}
                          </td>
                          <td className="whitespace-nowrap px-4 py-3.5 align-top font-medium text-espresso">
                            {formatCurrencyINR(order.total)}
                          </td>
                          <td className="px-4 py-3.5 align-top text-xs">
                            <div className="font-medium text-ink">
                              {order.courier || '—'}
                            </div>
                            {order.awb ? (
                              <div className="mt-1 flex items-center gap-1 font-mono text-ink-muted">
                                <span>{order.awb}</span>
                                <CopyButton
                                  text={order.awb}
                                  label="Copy"
                                  variant="ghost"
                                  size="sm"
                                />
                              </div>
                            ) : (
                              <span className="text-ink-muted">—</span>
                            )}
                          </td>
                          <td className="whitespace-nowrap px-4 py-3.5 align-top font-mono text-xs text-ink-muted">
                            {order.pincode || '—'}
                          </td>
                          <td className="whitespace-nowrap px-4 py-3.5 align-top text-xs text-ink-muted">
                            {order.shipped_at
                              ? formatTimestampIST(order.shipped_at)
                              : 'Not shipped'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Mobile cards */}
                <div className="divide-y divide-border md:hidden">
                  {orders.map((order) => (
                    <article key={order.order_id} className="space-y-3 p-4">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-sm font-semibold text-espresso">
                            {order.order_id}
                          </span>
                          <CopyButton
                            text={order.order_id}
                            label="Copy"
                            variant="ghost"
                            size="sm"
                          />
                        </div>
                        <StatusBadge status={order.status} />
                      </div>

                      <p className="break-words text-sm text-ink">
                        {order.items || '—'}
                      </p>

                      <dl className="grid grid-cols-2 gap-3 text-xs">
                        <div>
                          <dt className="text-ink-muted">Total</dt>
                          <dd className="mt-0.5 font-semibold text-espresso">
                            {formatCurrencyINR(order.total)}
                          </dd>
                        </div>
                        <div>
                          <dt className="text-ink-muted">Pincode</dt>
                          <dd className="mt-0.5 font-mono text-ink">
                            {order.pincode || '—'}
                          </dd>
                        </div>
                        <div className="col-span-2">
                          <dt className="text-ink-muted">Created</dt>
                          <dd className="mt-0.5 text-ink">
                            {formatTimestampIST(order.created_at)}
                          </dd>
                        </div>
                        <div>
                          <dt className="text-ink-muted">Courier</dt>
                          <dd className="mt-0.5 text-ink">
                            {order.courier || '—'}
                          </dd>
                        </div>
                        <div>
                          <dt className="text-ink-muted">AWB</dt>
                          <dd className="mt-0.5 flex items-center gap-1 font-mono text-ink">
                            <span>{order.awb || '—'}</span>
                            {order.awb && (
                              <CopyButton
                                text={order.awb}
                                label="Copy"
                                variant="ghost"
                                size="sm"
                              />
                            )}
                          </dd>
                        </div>
                        <div className="col-span-2">
                          <dt className="text-ink-muted">Shipped</dt>
                          <dd className="mt-0.5 text-ink">
                            {order.shipped_at
                              ? formatTimestampIST(order.shipped_at)
                              : 'Not shipped'}
                          </dd>
                        </div>
                      </dl>
                    </article>
                  ))}
                </div>
              </>
            )}
          </section>
        </div>
      )}
    </div>
  )
}
