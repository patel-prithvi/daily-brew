import {
  AlertTriangle,
  ArrowRight,
  CalendarClock,
  Info,
  Package,
  RefreshCw,
} from 'lucide-react'
import Button from '../ui/Button'
import CopyButton from '../ui/CopyButton'
import EmptyState from '../ui/EmptyState'
import ErrorBanner from '../ui/ErrorBanner'
import LoadingSkeleton from '../ui/LoadingSkeleton'
import Pagination from '../ui/Pagination'
import {
  formatCurrencyINR,
  formatNumber,
  formatOverdueLabel,
  formatTimestampIST,
} from '../../utils/formatters'

export default function DelayedShipmentsPanel({
  data,
  loading,
  refreshing,
  error,
  page,
  onPageChange,
  onRefresh,
  onViewCustomerOrders,
}) {
  const orders = data?.orders ?? []
  const totalDelayed = data?.total_delayed ?? 0
  const totalPages = data?.total_pages ?? 1

  return (
    <div className="space-y-6">
      {/* Header & threshold explanation */}
      <section className="surface-card p-5 sm:p-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-3">
              <h3 className="text-base font-semibold text-espresso">
                Delayed shipments
              </h3>
              {data && (
                <span className="inline-flex items-center rounded-sm border border-red-200 bg-red-50 px-2.5 py-0.5 text-xs font-semibold text-red-800">
                  {formatNumber(totalDelayed)} delayed
                </span>
              )}
            </div>

            <p className="flex items-start gap-2 text-xs leading-relaxed text-ink-muted sm:text-sm">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-coffee" aria-hidden="true" />
              <span>
                Delayed shipments are orders with status{' '}
                <code className="rounded bg-cream-muted px-1 py-0.5 font-mono text-xs text-espresso">
                  shipped
                </code>{' '}
                and{' '}
                <code className="rounded bg-cream-muted px-1 py-0.5 font-mono text-xs text-espresso">
                  shipped_at
                </code>{' '}
                strictly more than seven days before the fixed dataset snapshot.
              </span>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {data?.as_of && (
              <span className="inline-flex items-center gap-1.5 rounded-md border border-border bg-cream px-3 py-1.5 text-xs text-ink-muted">
                <CalendarClock className="h-3.5 w-3.5 text-coffee" aria-hidden="true" />
                <span>Snapshot: {formatTimestampIST(data.as_of)}</span>
              </span>
            )}

            <Button
              variant="outline"
              size="sm"
              loading={refreshing}
              disabled={loading || refreshing}
              onClick={onRefresh}
            >
              {!refreshing && <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />}
              <span>Refresh</span>
            </Button>
          </div>
        </div>
      </section>

      {/* Error */}
      {error && (
        <ErrorBanner
          title="Unable to load delayed shipments"
          message={error}
          onRetry={onRefresh}
          retryLabel="Retry"
        />
      )}

      {/* Initial loading */}
      {loading && !data && (
        <div className="surface-card p-5">
          <LoadingSkeleton lines={6} />
        </div>
      )}

      {/* Empty state */}
      {!loading && !error && data && orders.length === 0 && (
        <EmptyState
          icon={Package}
          heading="No delayed shipments on this page"
          description={
            totalDelayed === 0
              ? 'All shipped orders are within the 7-day delivery window.'
              : 'There are no delayed shipment records on the requested page.'
          }
        />
      )}

      {/* Records */}
      {data && orders.length > 0 && (
        <section aria-label="Delayed shipment records" className="surface-card overflow-hidden">
          {loading && (
            <div className="border-b border-border bg-cream-muted/60 px-5 py-2 text-xs font-medium text-ink-muted">
              Loading page {page}...
            </div>
          )}

          {/* Desktop table */}
          <div className="hidden overflow-x-auto lg:block">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-border bg-cream/70 text-xs font-semibold uppercase tracking-wide text-ink-muted">
                  <th className="px-4 py-3">Order ID</th>
                  <th className="px-4 py-3">Customer</th>
                  <th className="px-4 py-3">Courier &amp; AWB</th>
                  <th className="px-4 py-3">Shipped</th>
                  <th className="px-4 py-3">Elapsed</th>
                  <th className="px-4 py-3">Overdue</th>
                  <th className="px-4 py-3">Order value</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {orders.map((order) => (
                  <tr key={order.order_id} className="hover:bg-cream/40">
                    <td className="whitespace-nowrap px-4 py-3.5 align-top font-mono font-semibold text-espresso">
                      {order.order_id}
                    </td>
                    <td className="px-4 py-3.5 align-top">
                      <div className="font-medium text-ink">
                        {order.customer_name || '—'}
                      </div>
                      <div className="mt-0.5 font-mono text-xs text-ink-muted">
                        {order.customer_phone}
                      </div>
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
                    <td className="whitespace-nowrap px-4 py-3.5 align-top text-xs text-ink-muted">
                      {formatTimestampIST(order.shipped_at)}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 align-top text-xs text-ink">
                      {formatNumber(order.days_since_shipment)} days
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 align-top">
                      <span className="inline-flex items-center gap-1 rounded-sm border border-red-200 bg-red-50 px-2 py-0.5 text-xs font-medium text-red-800">
                        <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                        <span>{formatOverdueLabel(order.days_overdue)}</span>
                      </span>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 align-top font-medium text-espresso">
                      {formatCurrencyINR(order.total)}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 text-right align-top">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => onViewCustomerOrders?.(order.customer_phone)}
                      >
                        <span>View customer orders</span>
                        <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Mobile & tablet cards */}
          <div className="divide-y divide-border lg:hidden">
            {orders.map((order) => (
              <article key={order.order_id} className="space-y-3 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="font-mono text-sm font-semibold text-espresso">
                      {order.order_id}
                    </span>
                    <p className="text-sm font-medium text-ink">
                      {order.customer_name || '—'} ·{' '}
                      <span className="font-mono text-xs text-ink-muted">
                        {order.customer_phone}
                      </span>
                    </p>
                  </div>
                  <span className="inline-flex items-center gap-1 rounded-sm border border-red-200 bg-red-50 px-2 py-0.5 text-xs font-medium text-red-800">
                    <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                    <span>{formatOverdueLabel(order.days_overdue)}</span>
                  </span>
                </div>

                <dl className="grid grid-cols-2 gap-3 text-xs">
                  <div>
                    <dt className="text-ink-muted">Courier</dt>
                    <dd className="mt-0.5 text-ink">{order.courier || '—'}</dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">AWB</dt>
                    <dd className="mt-0.5 font-mono text-ink">
                      {order.awb || '—'}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Days since shipment</dt>
                    <dd className="mt-0.5 text-ink">
                      {formatNumber(order.days_since_shipment)} days
                    </dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Order value</dt>
                    <dd className="mt-0.5 font-semibold text-espresso">
                      {formatCurrencyINR(order.total)}
                    </dd>
                  </div>
                  <div className="col-span-2">
                    <dt className="text-ink-muted">Shipped</dt>
                    <dd className="mt-0.5 text-ink">
                      {formatTimestampIST(order.shipped_at)}
                    </dd>
                  </div>
                </dl>

                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => onViewCustomerOrders?.(order.customer_phone)}
                  className="w-full sm:w-auto"
                >
                  <span>View customer orders</span>
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Button>
              </article>
            ))}
          </div>

          {/* Pagination */}
          <div className="border-t border-border bg-cream/40 px-4 py-3.5 sm:px-6">
            <Pagination
              page={page}
              totalPages={totalPages}
              disabled={loading || refreshing}
              onPageChange={onPageChange}
            />
          </div>
        </section>
      )}
    </div>
  )
}
